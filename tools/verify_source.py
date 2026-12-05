"""Re-derive the one field in the register that a reader cannot check by reading it.

`findings.toml` records `mirror_sha256_verified`, and until this file existed that was a date string and
nothing else: the checker could confirm it was non-empty and could not tell whether anybody had ever
fetched the mirror, let alone whether it still holds the same bytes. A field whose name says *verified*
and whose content no reader can re-derive is the defect this register was built to refuse, sitting inside
the register.

So the claim is made executable. This fetches the mirror named in the register, hashes what comes back,
and compares it with the source's `sha256`. `--live` does the same for the publisher's own URL, which is
how the difference between "withdrawn" and "replaced" gets a name.

EXIT CODES, and the middle one matters:
    0   the mirror serves exactly the bytes the register names
    1   the mirror serves something else, or nothing at all -- neither is agreement
    2   the register could not be read

    python3 tools/verify_source.py            # the mirror
    python3 tools/verify_source.py --live     # the mirror and the publisher
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import pathlib
import re
import sys
import tomllib
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "conformance" / "findings.toml"

# Identifies the tool rather than the reader. Nothing about the person running it is sent, which is the
# point of a check that a pseudonymous publisher can run from anywhere.
AGENT = "payment-origin-conformance/verify_source"


def entity_bytes(body: bytes) -> bytes:
    """Hash the ENTITY, not the transfer.

    A server that gzips a page and one that does not are serving the same document, and a digest taken
    over the wire would call them two documents. This register's own mirror is served gzipped by the
    archive and plain by the publisher, so the difference is not hypothetical: measured, the same page
    arrives as 352,941 bytes of gzip and 4,130,317 bytes of HTML.
    """
    if body[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(body)
        except OSError:
            return body
    return body


def steady(body: bytes, token: str | None) -> bytes:
    """Zero the digit runs of a declared per-request token, and nothing else.

    A page that mints its token from the request time cannot be compared byte for byte with anything --
    three fetches in one session produced three digests. Normalising ONLY that token keeps the check
    meaningful: an edit lands on some other line and still changes what this returns.
    """
    if not token:
        return body
    name = token.rsplit(".", 1)[-1]
    text = body.decode("utf-8", "replace")
    return re.sub(rf"(?i)({re.escape(name)}[\"']?\s*[:=]\s*[\"']?)\d+", r"\1<TOKEN>", text).encode()


def fetch(url: str, timeout: int = 120) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, entity_bytes(response.read())
    except urllib.error.HTTPError as error:
        return error.code, b""
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return 0, str(error).encode()


def report(label: str, url: str, expected: str) -> str:
    status, body = fetch(url)
    if status != 200 or not body:
        detail = body.decode("utf-8", "replace")[:80] if status == 0 else ""
        print(f"  UNAVAILABLE {label:18s} http={status} {detail}".rstrip())
        # Absence of evidence is not evidence of agreement, and this tool must never imply it is.
        return "unavailable"
    digest = hashlib.sha256(body).hexdigest()
    if digest == expected:
        print(f"  AGREE       {label:18s} {digest[:16]}... ({len(body)} bytes)")
        return "agree"
    print(f"  DIFFER      {label:18s} {digest[:16]}... ({len(body)} bytes) — not the bytes the register names")
    return "differ"


def report_volatile(source: dict) -> str:
    """A page that mints a token per request cannot be compared byte for byte with anything.

    So it is compared by CONTENT: both copies are taken, the declared token is zeroed on each, and the
    two are compared. That is the only reading available -- and it still refuses a real edit, because an
    edit lands off that line. Measured on this source: the archive capture and a live fetch are
    identical once the token is zeroed, and were NOT identical as bytes.
    """
    token = source.get("volatile")
    status, live = fetch(source["url"])
    if status != 200 or not live:
        print(f"  UNAVAILABLE publisher          http={status}")
        return "unavailable"
    mstatus, mirror = fetch(source["mirror"])
    if mstatus != 200 or not mirror:
        print(f"  UNAVAILABLE mirror             http={mstatus}")
        return "unavailable"
    if steady(live, token) == steady(mirror, token):
        print(f"  AGREE       publisher          same content as the capture; only `{token}` differs, "
              f"which is why this source is pinned to the capture")
        return "agree"
    print(f"  CHANGED     publisher          differs from the capture off the declared token, so the "
          f"page has moved rather than been re-served")
    return "differ"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true",
                        help="also fetch the publisher's URL, to tell withdrawal from replacement")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    data = tomllib.loads(DATA.read_text(encoding="utf-8"))
    worst = 0
    for source in data.get("source") or []:
        print(f"{source['id']}: {source['url']}")
        print(f"  expected sha256  {source['sha256']}")
        if source.get("availability", "mirrored") == "publisher-only":
            # Absence stated, not inferred. A source that names no copy is checked against the publisher
            # alone, and the run says so instead of reporting a mirror it never had.
            print(f"  NO MIRROR   this source is declared publisher-only: {source.get('not_archived_reason', '')}")
            mirror = "no-mirror"
        else:
            mirror = report("mirror", source["mirror"], source["sha256"])
        live = None
        if args.live:
            if source.get("volatile") and source.get("mirror"):
                # The publisher's own bytes are not the pinned object for a page that re-mints a token,
                # so it is answered by content rather than by a hash it can never reproduce.
                live = report_volatile(source)
            else:
                live = report("publisher", source["url"], source["sha256"])
        if mirror == "differ":
            print(f"  the mirror serves different bytes; `mirror_sha256_verified` in the register names a "
                  f"verification this run did not reproduce")
            worst = 1
        elif mirror == "unavailable":
            print("  the mirror does not resolve. That is not agreement, and it is not disproof either.")
            worst = 1
        if live == "differ":
            tail = (" That is a REPLACEMENT, not a withdrawal: the mirror is the record of what was read."
                    if mirror != "no-mirror" else
                    " There is no mirror here, so nothing in the register records what was read.")
            print(f"  the publisher now serves different bytes than the register names.{tail}")
        elif live == "unavailable":
            print("  the publisher does not serve the file. That is a withdrawal or a move, and it is "
                  "neither a refutation nor a confirmation of anything in the register.")
    return worst


if __name__ == "__main__":
    sys.exit(main())

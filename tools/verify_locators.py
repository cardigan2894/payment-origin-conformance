"""Check every page number in the register against the page it points at.

WHY THIS EXISTS. Every locator in this register was once written from the document's own table of contents,
and five of the six were wrong: the contents listed Requirement #10 at page 16 where the body prints it at
17, and an annex table's contents entry sits one to two pages before the row a finding actually cites. A
page number copied from a contents list is a statement about how a document is organised, not about what it
says -- the same error as citing a title instead of bytes, in the one field a reader uses to verify.

So each finding names a `locator_quote`: a short verbatim string that must be findable inside the page range
its clause cites. This tool extracts the text page by page, works out each page's PRINTED number (the PDF
page index and the printed number are not the same, because of cover pages and landscape annexes), and looks.

NOT EVERY SOURCE IS A PDF, and a page number is not a citation form an HTML page has. A finding that cites
a page of a document that has no pages cannot be graded by this tool at all, which is exactly the hole a
single-jurisdiction reading fell into: the second jurisdiction was available, and the register could not
cite it. So a locator may instead read `<source-id> anchor:<heading text>`, and then the document is text
rather than pages: the heading must appear in the bytes, and so must the `locator_quote`, or the citation
is refused BY NAME. A refusal that quietly becomes a skip is the same defect it exists to catch.

    python3 tools/verify_locators.py --pdf cpmi-final=path/to/report.pdf
    python3 tools/verify_locators.py --html fedwire-faq=path/to/page.html
    python3 tools/verify_locators.py --fetch     # download every source, check each hash, then verify

`--pdf` and `--html` take `<source-id>=<path>` and repeat, because a locator belongs to the document its
finding cites: resolving every page number against one PDF would pass a locator that points into the wrong
document entirely.

A source may declare the bytes VOLATILE, naming a line the publisher re-mints on every request. A hash of
such a page is a field nobody can re-derive, so the register records the hash of that one line's digits
blanked and this tool computes the same thing -- for the source's declared marker only. Nothing else about
the body is touched, and a body that differs anywhere else still fails the hash and is refused.

Exit codes: 0 every locator found; 1 at least one not found or refused by name; 2 the register or a
document could not be read, or a finding cites a source nobody supplied a copy of.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verify_source import entity_bytes  # one rule, one implementation: what the entity's bytes are

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "conformance" / "findings.toml"
AGENT = "payment-origin-conformance/verify_locators"

# `p.17`, `pp.35-37` and the en-dash form all parse. Anything else is a clause this tool cannot check, and
# it says so rather than passing.
RANGE = re.compile(r"pp?\.(\d{1,3})(?:\s*[-\u2013]\s*(\d{1,3}))?")
# An anchor locator, for a source that has no pages: `<source-id> anchor:<heading text>`.
ANCHOR = re.compile(r"\banchor:(.*)$")
# Publishers do not agree on how a page number is written, and this check has to read several. The first
# version understood only a lone number on its own line, which worked for one document and found THREE
# numbered pages out of 1,046 in another, whose footer reads "Page 713 of 1046" -- so every locator in that
# document was reported unfound. An extractor that assumes one publisher's footer is a check that grades
# house style. It failed closed here, which is the only reason it was noticed.
STANDALONE_NUMBER = re.compile(r"^\s*(\d{1,3})\s*$")
PAGE_OF = re.compile(r"\bpage\s+(\d{1,4})\s+of\s+\d{1,4}\b", re.I)
LEADING_NUMBER = re.compile(r"^\s*(\d{1,4})\s{2,}\S")


def squash(text: str) -> str:
    """Whitespace and quote marks are typography. A needle is compared without them."""
    return re.sub(r"[\s\u2018\u2019\u201c\u201d'\"]+", " ", text).strip().lower()


def contains(needle: str, haystack: str) -> bool:
    """Does the page contain the needle, allowing for the ways a PDF breaks a line?

    A needle with no spaces in it is a token -- an XML path, a tag name -- and the only thing that can
    happen to it in extraction is a line break inside it. `/UndrlygCstmrCdtTrf/` followed by `UltmtDbtr/Nm`
    on the next line is one path, and normalising whitespace to a single space inserted a space into the
    middle of it, which is how a real locator was reported missing. A needle WITH spaces is prose, and there
    a space is meaningful, so it keeps the single-space form and cannot match across a gap in the text.
    """
    if needle in squash(haystack):
        return True
    if " " not in needle:
        return needle in re.sub(r"\s+", "", haystack.lower())
    return False


class AnchorRefusal(Exception):
    """A named refusal, so a control can assert WHICH check failed rather than that something did."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def anchor_heading(locator: str) -> str | None:
    """The heading an anchor locator names, or None if this locator is not an anchor at all.

    `fedwire-faq anchor:Ultimate Creditor and Ultimate Debtor Questions` is a citation into a document
    with no pages: the thing a reader scrolls to is a heading, and the thing that can be checked is that
    the heading is there. An `anchor:` with nothing after it parses to the empty string rather than to
    None, because the two are different defects -- an unresolvable form and an absent heading -- and a
    parser that folded them together would report the wrong one.
    """
    match = ANCHOR.search(locator)
    return match.group(1).strip() if match else None


def resolve_anchor(finding: dict, document: str) -> None:
    """Refuse by name unless the named heading and the locator_quote are both in the document's bytes.

    Both halves are required and neither is a formality. The heading is what the citation points at; the
    quote is the evidence that the page still says what the finding says it says. Checking only the
    heading would pass any page that still has the section -- which is every page, after an edit that
    rewrites the answer under it.
    """
    heading = anchor_heading(_text(finding, "locator"))
    if not heading:
        raise AnchorRefusal("ANCHOR-WITHOUT-A-HEADING",
                            f"{finding.get('id', '?')} cites an anchor and names no heading")
    if not contains(squash(heading), document):
        raise AnchorRefusal("ANCHOR-HEADING-NOT-FOUND",
                            f"{finding.get('id', '?')} cites the heading {heading!r}, which is not in the "
                            f"document it names")
    needle = squash(_text(finding, "locator_quote"))
    if not needle:
        raise AnchorRefusal("ANCHOR-WITHOUT-A-LOCATOR-QUOTE",
                            f"{finding.get('id', '?')} names a heading and no string that must be under it")
    if not contains(needle, document):
        raise AnchorRefusal("ANCHOR-QUOTE-NOT-FOUND",
                            f"{finding.get('id', '?')}'s locator_quote {needle[:44]!r} is not in the "
                            f"document it cites, so the anchor checks nothing")


def _text(entry: dict, field: str) -> str:
    value = entry.get(field)
    return value.strip() if isinstance(value, str) else ""


def page_texts(pdf: pathlib.Path) -> list[str]:
    """One string per PDF page, in order."""
    count = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    total = int(re.search(r"Pages:\s+(\d+)", count).group(1))
    texts = []
    for i in range(1, total + 1):
        out = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), str(pdf), "-"],
                             capture_output=True, text=True, check=True).stdout
        texts.append(out)
    return texts


def printed_numbers(texts: list[str]) -> dict[int, int]:
    """PDF page index -> the number printed on that page.

    They are not the same number. This document has five unnumbered front pages, and its annex tables are
    landscape, so a reader turning to "page 38" and this tool counting pages both need a map. The printed
    number is the standalone number nearest the foot of the page.
    """
    mapping: dict[int, int] = {}
    for index, text in enumerate(texts, start=1):
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        for line in reversed(lines[-4:]):
            match = PAGE_OF.search(line) or STANDALONE_NUMBER.match(line) or LEADING_NUMBER.match(line)
            if match:
                mapping[index] = int(match.group(1))
                break
        else:
            # Some documents print the number only in a running header.
            for line in lines[:2]:
                match = PAGE_OF.search(line) or LEADING_NUMBER.match(line)
                if match:
                    mapping[index] = int(match.group(1))
                    break
    return mapping


def fetch_source(source: dict, suffix: str = ".pdf") -> pathlib.Path:
    """Download one source and refuse it unless it is the document the register names.

    One function per source, not one function for the register: a locator belongs to whichever document
    its finding cites, and this check is meaningless if every page number is resolved against a single
    PDF. Each downloaded file is cached under its own id so a second run costs nothing.
    """
    cache = pathlib.Path(tempfile.gettempdir()) / "verify-locators" / f"{source['id']}{suffix}"
    if cache.exists() and hashlib.sha256(cache.read_bytes()).hexdigest() == source["sha256"]:
        print(f"verify_locators: {source['id']} cached, hash matches")
        return cache
    # A page that re-mints a token cannot be fetched stably from its publisher, so its PINNED copy is the
    # archive capture -- which is frozen, and therefore the only bytes a reader can reproduce. Fetching the
    # publisher and normalising was the earlier design; it produced a digest the register never recorded,
    # so `--fetch` refused this source on every run. One rule now, and it lives in the register.
    url = (source.get("mirror") or source["url"]) if _text(source, "volatile") else source["url"]
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=180) as response:
        body = entity_bytes(response.read())
    digest = hashlib.sha256(body).hexdigest()
    if digest != source["sha256"]:
        raise SystemExit(f"verify_locators: {source['id']} -- {url} serves {digest[:16]}..., the "
                         f"register names {source['sha256'][:16]}...; refusing to check locators against a "
                         f"different document")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(body)
    print(f"verify_locators: {source['id']} fetched {len(body)} bytes from {url}, sha256 {digest[:16]}... "
          f"-- the document the register names")
    return cache


NUMBER_WORD = {word: value for value, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
# A population that counts a document's own furniture: "the thirteen message tables in Annex 3". The
# figure is checkable against the document, so it is checked against the document.
ANNEX_POPULATION = re.compile(r"the (\w+) message tables? in Annex 3", re.IGNORECASE)
ANNEX_TABLE = re.compile(r"Table A3\.(\d+)")


def annex_table_count(by_printed: dict[int, str]) -> int:
    """How many tables the document itself names in Annex 3. Read off the document, not off the register."""
    found: set[str] = set()
    for text in by_printed.values():
        found.update(ANNEX_TABLE.findall(text))
    return len(found)


def check_populations(findings: list[dict],
                      pages: dict[str, tuple[dict[int, str], dict[int, int]]]) -> int:
    """A population is a claim about a document's extent, and this register printed a figure for one.

    The arm that reads populations only asked whether one was NAMED. It was named, and the number in it
    was wrong: nine tables where the report names thirteen. A named population carrying an untrue count
    is the same defect as no population at all, one layer further in.
    """
    counts = {ident: annex_table_count(by_printed) for ident, (by_printed, _) in pages.items()}
    counting = {ident: n for ident, n in counts.items() if n}
    broken = 0
    for finding in findings:
        match = ANNEX_POPULATION.search(finding.get("population", ""))
        if not match:
            continue
        claimed = NUMBER_WORD.get(match.group(1).lower())
        if claimed is None:
            print(f"  UNREADABLE  {finding['id']}  population names {match.group(1)!r}, not a readable count")
            broken += 1
            continue
        if len(counting) != 1:
            print(f"  AMBIGUOUS   {finding['id']}  {len(counting)} document(s) carry an Annex 3 "
                  f"({sorted(counting)}); a count cannot be checked against more than one")
            broken += 1
            continue
        ident, actual = next(iter(counting.items()))
        if actual == claimed:
            print(f"  ok          {finding['id']}  population count matches {ident} ({actual} Annex 3 tables)")
        else:
            print(f"  MISMATCH    {finding['id']}  population says {claimed} message tables in Annex 3; "
                  f"{ident} names {actual}")
            broken += 1
    return broken


def _cited_source(finding: dict) -> str:
    """The source id a locator names, which is its first word for every form this register uses."""
    return _text(finding, "locator").split()[0] if _text(finding, "locator").split() else ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", action="append", metavar="ID=PATH", default=[],
                        help="a local copy of one page-cited source, as <source-id>=<path>; repeatable")
    parser.add_argument("--html", action="append", metavar="ID=PATH", default=[],
                        help="a local copy of one anchor-cited source, as <source-id>=<path>; repeatable")
    parser.add_argument("--fetch", action="store_true",
                        help="download every source named in the register, verifying each hash first")
    args = parser.parse_args()

    data = tomllib.loads(DATA.read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in data.get("source") or []}
    findings = data.get("finding") or []

    local: dict[str, pathlib.Path] = {}
    supplied_as: dict[str, str] = {}
    for flag, given in (("--pdf", args.pdf), ("--html", args.html)):
        for spec in given:
            if "=" not in spec:
                print(f"verify_locators: {flag} takes <source-id>=<path>, not {spec!r}", file=sys.stderr)
                return 2
            ident, _, raw = spec.partition("=")
            if ident not in sources:
                print(f"verify_locators: {flag} names {ident!r}, which is in no `[[source]]`",
                      file=sys.stderr)
                return 2
            local[ident] = pathlib.Path(raw).expanduser()
            supplied_as[ident] = flag

    anchored = [anchor_heading(_text(f, "locator")) is not None for f in findings]
    page_ids = sorted({_cited_source(f) for f, is_anchor in zip(findings, anchored) if not is_anchor})
    anchor_ids = sorted({_cited_source(f) for f, is_anchor in zip(findings, anchored) if is_anchor})

    # The flag has to match the form the register cites. A PDF handed to --html is parsed as text and a page
    # handed to --pdf is handed to poppler; either way the failure would arrive as a traceback from a tool
    # that was never meant to see that file, which reads as this checker being broken rather than as a
    # citation form mismatch. So it is refused here, with its own words.
    for ident, flag in supplied_as.items():
        wanted = "--html" if ident in anchor_ids else "--pdf"
        if flag != wanted:
            print(f"verify_locators: {ident} is supplied with {flag} and the register cites it by "
                  f"{'heading' if wanted == '--html' else 'page'}; pass {wanted} {ident}=<path>",
                  file=sys.stderr)
            return 2

    missing = {}
    if not args.fetch:
        for ident in page_ids:
            if ident not in local:
                missing[ident] = "--pdf"
        for ident in anchor_ids:
            if ident not in local:
                missing[ident] = "--html"
    if missing:
        ident, flag = sorted(missing.items())[0]
        print(f"verify_locators: no document supplied for {sorted(missing)}; pass {flag} {ident}=<path> "
              f"or --fetch. A finding whose document is absent is not checked, and this tool does not "
              f"report an unchecked locator as resolved", file=sys.stderr)
        return 2

    pages: dict[str, tuple[dict[int, str], dict[int, int]]] = {}
    if page_ids:
        for tool in ("pdftotext", "pdfinfo"):
            if shutil.which(tool) is None:
                print(f"verify_locators: {tool} is missing; install poppler-utils", file=sys.stderr)
                return 2
        for ident in page_ids:
            path = local.get(ident) or fetch_source(sources[ident])
            texts = page_texts(path)
            printed = printed_numbers(texts)
            by_printed: dict[int, str] = {}
            for index, number in printed.items():
                by_printed[number] = by_printed.get(number, "") + "\n" + texts[index - 1]
            pages[ident] = (by_printed, printed)
            print(f"verify_locators: {ident} -- {len(printed)} numbered page(s) of {len(texts)}")

    documents: dict[str, str] = {}
    for ident in anchor_ids:
        path = local.get(ident) or fetch_source(sources[ident], ".html")
        body = path.read_bytes()
        documents[ident] = body.decode("utf-8", "replace")
        print(f"verify_locators: {ident} -- {len(body)} bytes, cited by heading rather than page")

    broken = 0
    for finding, is_anchor in zip(findings, anchored):
        clause = _text(finding, "clause")
        ident = _cited_source(finding)
        if is_anchor:
            heading = anchor_heading(_text(finding, "locator")) or ""
            try:
                resolve_anchor(finding, documents.get(ident, ""))
            except AnchorRefusal as refusal:
                print(f"  NOT FOUND   {finding['id']}  {ident} {refusal.code}: {refusal.detail}")
                broken += 1
            else:
                print(f"  FOUND       {finding['id']}  {ident} anchor    {heading[:44]!r}")
            continue
        needle = squash(_text(finding, "locator_quote"))
        match = RANGE.search(clause)
        if not needle:
            print(f"  NOT FOUND   {finding['id']}  no locator_quote")
            broken += 1
            continue
        if not match or ident not in pages:
            print(f"  NOT FOUND   {finding['id']}  clause {clause!r} / locator {finding.get('locator')!r} "
                  f"is neither a page in the clause nor an anchor in the locator")
            broken += 1
            continue
        by_printed, _ = pages[ident]
        first = int(match.group(1))
        last = int(match.group(2) or first)
        window = "\n".join(by_printed.get(n, "") for n in range(first, last + 1))
        if contains(needle, window):
            span = f"p.{first}" if first == last else f"pp.{first}-{last}"
            # Say where ELSE the needle turns up. A needle shared with a neighbouring page or a sibling
            # requirement cannot distinguish a right locator from a wrong one -- that is how this check
            # first "confirmed" a page that carried a different requirement's near-identical sentence.
            elsewhere = sorted(n for n, text in by_printed.items()
                               if contains(needle, text) and not first <= n <= last)
            note = f"   also on pp. {elsewhere}" if elsewhere else ""
            print(f"  FOUND       {finding['id']}  {ident} {span:9s} {needle[:44]!r}{note}")
        else:
            absent = [n for n in range(first, last + 1) if n not in by_printed]
            detail = f" (no page numbered {absent})" if absent else ""
            print(f"  NOT FOUND   {finding['id']}  {ident} {clause!r} {needle[:36]!r}{detail}")
            broken += 1

    population_broken = check_populations(findings, pages)
    if broken or population_broken:
        if broken:
            print(f"\nverify_locators: {broken} of {len(findings)} locator(s) do not resolve where they "
                  f"say they point", file=sys.stderr)
        if population_broken:
            print(f"\nverify_locators: {population_broken} population figure(s) do not match the document",
                  file=sys.stderr)
        return 1
    print(f"\nverify_locators: {len(findings)}/{len(findings)} citations resolve where they say they point "
          f"(across {len(page_ids)} document(s) cited by page and {len(anchor_ids)} by heading)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Run every gate this repository has, in one command, and report one exit status.

WHY THIS EXISTS. The gates were a list in a README, which means the repository's answer to "is it sound?"
was six commands a reader had to remember and five chances to run four of them. This repository has already
paid for that once: a handoff document carried a wrong hash for at least one release while every individual
gate reported clean, because no gate looked at the set of files a stranger receives.

OFFLINE BY DEFAULT. Everything here runs with no network, so it works on a plane, in CI, and in five years
when a publisher has moved. `--online` adds the two checks that must fetch: whether each mirror still holds
the bytes the register names, and whether each page number resolves inside the document it cites.
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PYTHON = sys.executable


def run(label: str, argv: list[str], cwd: pathlib.Path = ROOT) -> bool:
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True)
    if proc.returncode == 0:
        # unittest writes its summary to stderr, so the useful line is whichever stream has one.
        lines = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
        detail = next((l for l in reversed(lines) if l.strip()), "")
        print(f"  ok    {label:34} {detail.strip()[:70]}")
        return True
    print(f"  FAIL  {label}")
    for line in (proc.stderr or proc.stdout or "").strip().splitlines():
        print(f"        {line}")
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--online", action="store_true",
                    help="also fetch: mirrors, and each source PDF for its page numbers")
    args = ap.parse_args()

    print(f"checking {ROOT}")
    checks = [
        ("register and note agree", [PYTHON, "tools/check_conformance.py", "--check"]),
        ("every arm fires on a broken copy", [PYTHON, "tools/check_conformance.py", "--control"]),
        ("unit tests", [PYTHON, "-m", "unittest", "discover", "-s", "tools/tests", "-p", "test_*.py"]),
        ("dist/ is current", [PYTHON, "tools/build_release.py", "--check"]),
        ("the document is publishable", [PYTHON, "tools/build_release.py", "--publish"]),
        ("every published file matches SHA256SUMS", ["sha256sum", "-c", "SHA256SUMS"]),
    ]
    fails = sum(0 if run(label, argv, ROOT / "dist" if argv[0] == "sha256sum" else ROOT) else 1
                for label, argv in checks)

    if args.online:
        fails += 0 if run("mirrors still hold the bytes", [PYTHON, "tools/verify_source.py"]) else 1
        fails += 0 if run("every page number resolves", [PYTHON, "tools/verify_locators.py", "--fetch"]) else 1
    else:
        print("  skip  mirrors and page numbers (offline; pass --online to fetch)")

    print()
    print("clean" if not fails else f"{fails} check(s) failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

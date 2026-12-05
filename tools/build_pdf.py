"""Render `dist/reading.md` to a PDF, so the reading can be uploaded somewhere that wants one file.

Zenodo, preprint servers and most repositories accept a PDF and nothing else. The reading is Markdown
because it is graded and generated; this turns the same bytes into the form a reader can hold next to the
source document. It renders with a headless Chromium if one is present, and says so plainly if not --
a converter that silently produces nothing is worse than one that refuses.

The output is NOT committed: it is derived byte-for-byte from `dist/reading.md`, and a binary in a text
repository would drift from the file it was built from.

    python3 tools/build_pdf.py            # dist/reading.pdf
"""
from __future__ import annotations

import argparse
import html
import pathlib
import shutil
import subprocess
import sys
import tempfile

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "dist" / "reading.md"
TARGET = ROOT / "dist" / "reading.pdf"

CANDIDATES = (
    "chromium", "chromium-browser", "google-chrome", "google-chrome-stable",
    str(pathlib.Path.home() / ".cache/ms-playwright/chromium-1248/chrome-linux64/chrome"),
    str(pathlib.Path.home() / ".cache/ms-playwright/chromium-1217/chrome-linux64/chrome"),
)

CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font: 10.5pt/1.45 Georgia, 'Times New Roman', serif; color: #111; max-width: 100%; }
h1 { font-size: 17pt; line-height: 1.2; margin: 0 0 12pt; }
h2 { font-size: 12.5pt; margin: 18pt 0 6pt; border-bottom: 0.5pt solid #bbb; padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 14pt 0 4pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 8pt 0; }
th, td { border: 0.5pt solid #999; padding: 3pt 4pt; text-align: left; vertical-align: top; }
code { font: 8.5pt/1.3 'DejaVu Sans Mono', monospace; background: #f4f4f4; padding: 0 2pt;
       word-break: break-all; }
pre { background: #f4f4f4; padding: 6pt; font-size: 8.5pt; white-space: pre-wrap; }
a { color: #0b4f9e; text-decoration: none; word-break: break-all; }
blockquote { border-left: 2pt solid #bbb; margin-left: 0; padding-left: 8pt; color: #333; }
"""


def find_chromium() -> str | None:
    for candidate in CANDIDATES:
        found = shutil.which(candidate) or (candidate if pathlib.Path(candidate).exists() else None)
        if found:
            return found
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=pathlib.Path, default=TARGET)
    args = ap.parse_args()

    if not SOURCE.exists():
        print(f"build_pdf: {SOURCE.relative_to(ROOT)} is missing; run tools/build_release.py", file=sys.stderr)
        return 2
    chrome = find_chromium()
    if chrome is None:
        print("build_pdf: no Chromium found. Install chromium, or use tools/build_release.py --bundle "
              "and send the Markdown.", file=sys.stderr)
        return 2

    body = markdown.markdown(SOURCE.read_text(encoding="utf-8"),
                             extensions=["tables", "fenced_code", "sane_lists"])
    page = ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{html.escape('A conformance reading')}</title><style>{CSS}</style></head>"
            f"<body>{body}</body></html>")

    with tempfile.TemporaryDirectory() as tmp:
        rendered = pathlib.Path(tmp) / "reading.html"
        rendered.write_text(page, encoding="utf-8")
        proc = subprocess.run(
            [chrome, "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
             f"--print-to-pdf={args.out}", rendered.as_uri()],
            capture_output=True, text=True)
        if proc.returncode != 0 or not args.out.exists():
            print(f"build_pdf: chromium refused -- {(proc.stderr or proc.stdout).strip()[:300]}",
                  file=sys.stderr)
            return 1

    digest = __import__("hashlib").sha256(args.out.read_bytes()).hexdigest()
    print(f"build_pdf: {args.out.relative_to(ROOT)} ({args.out.stat().st_size} bytes)")
    print(f"build_pdf: sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# payment-origin-conformance

A reading of one published requirement, the euro-area schemes that implement it, and the United States
high-value system's own account of the same element: does the harmonised cross-border payments data model
require the origin of a payment, and do the systems that adopt it?

**Published:** DOI [10.5281/zenodo.24853249](https://doi.org/10.5281/zenodo.24853249). The archived
record carries the same two files as `dist/`, byte for byte, so a reader can reach the reading
without this repository and can check the record against it.

**The short answer is no, and the finding is narrower than that.** The requirement whose stated purpose
is to identify all persons involved in a cross-border payment requires a name and a minimum of postal
address. It does not require the party the payment came from. That party is optional in the customer
credit transfer and *not to be included* in the interbank one. And in the message built to resolve a
discrepancy, every element that could carry a **corrected** value is marked not to be included.

**→ Read the finding: [`conformance/README.md`](conformance/README.md)**

## What is here

| path | what it is |
| --- | --- |
| `conformance/README.md` | **the finding** — publishable as it stands: every source, every finding, what would refute each, and the stated limits |
| `conformance/findings.toml` | the register behind it, with the source's sha256 so a reader re-takes the same bytes rather than the same title |
| `conformance/foi-request.md` | *not part of the finding* — a draft public-records request to the Bank of England, unsent |
| `conformance/foi-request-fed.md` | *not part of the finding* — a draft FOIA request to the Federal Reserve Board (US), unsent |
| `tools/check_all.py` | **every gate in one command**, offline by default, one exit status |
| `tools/check_conformance.py` | joins the note to the register in both directions, with crafted controls |
| `tools/verify_source.py` | re-derives the one field a reader cannot check by reading: it fetches the mirror, hashes it, and says whether it still holds the bytes the register names |
| `tools/verify_locators.py` | checks every citation against the place it points at: each finding names a string that must be findable inside its cited range, and this looks for it — in the PDF at its printed page number, or in a document with no pages at its anchor heading |
| `tools/tests/test_conformance.py` | drives those arms again under a test runner |
| `tools/tests/test_release.py` | drives the release arms — stale sums, a member with no line, a hand-written digest in a companion, a revision label the document may not carry — on a temporary directory |
| `dist/reading.md` | **the whole thing in one file** — the note plus every finding's refutation and the source's hash, for publishing anywhere with no account and no build step |
| `dist/COVER-NOTE.md` | for a reader or a second host, to sit beside `reading.md` |
| `dist/HOST-HANDOFF.md` | for whoever hosts it: what to take, three steps, and what they are not taking on |
| `dist/SHA256SUMS` | the hashes of all three, so a host can be checked |
| `dist/payment-origin-conformance-<short-hash>.tar.gz` | **the four files in one archive** — this is the thing you send |
| `tools/build_release.py` | builds `dist/` from the note and the register, so the published file cannot drift from the register |
| `tools/build_pdf.py` | renders `dist/reading.md` to a PDF, for a repository or preprint server that accepts only one file. Not committed — it is derived |

## Method, in one line

Every claim is pinned to a page number and a hash; every finding states **what would refute it** before
it states what it found; and every finding that prints a figure names the population it ranges over.

The refutation rule is not decoration. A register of claims with no stated refutation is an advocacy
document, and this one is meant to survive a hostile reader rather than a friendly one.

## Check it

```sh
python3 tools/check_all.py            # every gate, offline, one exit status
python3 tools/check_all.py --online   # also fetches: each mirror's bytes, and each cited page
```

That runs six offline gates: the register and the note agree; every arm fires on a deliberately broken copy;
the tests pass; `dist/` is current; the document carries no unfilled template blank; and every published file
matches `SHA256SUMS`. `--online` adds the two that must fetch — whether each mirror still holds the bytes the
register names, and whether each page number resolves inside the document it cites.

**Why one command and not a list.** The gates used to be a list in this file, which meant the repository's
answer to "is it sound?" was six commands a reader had to remember and five chances to run four of them. This
repository has already paid for that: a handoff document carried a wrong hash for at least one release while
every individual gate reported clean, because no gate looked at the set of files a stranger receives.

The individual pieces, if you want one of them:

```sh
python3 tools/check_conformance.py --check     # the note and the register agree
python3 tools/check_conformance.py --control   # every arm fires, by name, on a broken copy
python3 tools/verify_source.py --live          # do the mirrors still hold the bytes named?
python3 tools/verify_locators.py --fetch       # does every citation point at the place it cites?
python3 tools/build_release.py                 # rebuild dist/reading.md and print its sha256
( cd dist && sha256sum -c SHA256SUMS )         # verify the three published files where they live
```

**The repository is not what gets published.** `dist/reading.md` is one self-contained file — including the
address of every archived source — and `python3 tools/build_pdf.py` renders it to a PDF for anywhere that
wants a single upload. A reader holds either next to the source documents and checks the citations. That is the whole verification, and it needs no account,
no network beyond the source, and no trust in whoever hosts it.

## What this is not

Not a finding about a payment, a bank or a jurisdiction. Not legal advice. Not a complaint. It names
its publisher because the terms require the source to be stated, and it accuses nobody of anything. It does not establish that any implementation does or does not
carry a field — only what the requirement says. The limits are stated in the note, including the one
that matters most: this reads a **proposal with a date**, by somebody who was not a party to it.

## Licence

Prose and register: **CC BY 4.0**. Code: **MIT**. Reuse with attribution — a reading nobody may reprint
is a reading nobody may check.

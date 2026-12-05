# Hand-off to a host

You are being asked to host or forward three files. **You do not need to endorse them, edit them, or
know who wrote them.** Everything a reader needs to check the reading is in the files, so hosting is the
whole job.

## What to take

| file | what it is |
| --- | --- |
| `reading.md` | the reading, self-contained — the argument plus every finding's refutation and the source's hash |
| `COVER-NOTE.md` | the note for a reader or a second host — host it beside `reading.md` |
| `SHA256SUMS` | the hashes of all three files, including this one |

Keep all three in one directory. **Do not edit any of them.** If you edit, the hash stops matching and
the artefact loses the one property that makes it worth anything.

## The three steps

1. **Put the three files somewhere stable** — a directory on a site you control, a repository, an
   archive. Any of these. A plain directory with directory listing enabled is enough.
2. **Publish the hash where it cannot be quietly changed** — in the page that links to the files, in a
   commit message, in a dated post. It does not need to be clever; it needs to be dated and outside the
   files themselves.
3. **Link to it with one sentence** — the sentence at the top of `COVER-NOTE.md` will do.

## How a reader checks it, in about ten minutes

They do not need you, and they do not need the author:

1. Fetch the CPMI *Harmonised ISO 20022 data requirements for enhancing cross-border payments*,
   Report to the G20, October 2023, from `bis.org`.
2. Confirm its **sha256** is
   `ab4864893a59197e1f5c2d3ccf4a49ba89d378f7b2890391c82e35bddc3fb2e8`.
3. Open the pages the reading cites and read the tables — every claim names its page.

For the files you are hosting:

```
sha256sum -c SHA256SUMS
```

That command reads `SHA256SUMS` and compares. **This note does not print the digests, and should not.**
A digest written by hand into prose drifts away from the file it describes; the copy in `SHA256SUMS`,
generated beside the artefact, is the only one that cannot. Do not add digests to this note.

## What you are not taking on

- **No allegation.** The reading names its publisher — the terms require the source to be stated, and an
  unsourced reading is not checkable — but it names no bank, no scheme and no payment, accuses no one, and
  says in its own opening that it is not a complaint and not legal advice. If it named a firm you would
  have a different decision to make; it does not.
- **No maintenance.** There is no dependency, no build step, no server, no tracking, no script that runs.
  Three static files.
- **No obligation to defend it.** If someone disputes it, point them at the source document and the
  page numbers. The reading states, for each finding, the observation that would refute it — so a
  disagreement has somewhere to land that is not you.

## If you would rather not host

Forward it to someone who will, or to one person who reads this area. **A single informed reader is
worth more than a thousand visits**, and forwarding costs you nothing.

## Licence

Prose is CC BY 4.0 and the code is MIT, so you may mirror, translate or excerpt it with attribution.
The quotations from the source document remain the publisher's and are reproduced briefly with the
source stated, which is what that publisher's own terms permit.

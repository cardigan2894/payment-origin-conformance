# A conformance reading: whether a published requirement requires the origin of a payment

**The answer is no, and the finding is narrower than that.** The requirement whose stated purpose is to
identify all persons involved in a cross-border payment requires a name and a minimum of postal address. It
does not require the party the payment came from. That party is optional in the customer credit transfer and
*not to be included* in the interbank one. And in the message built to resolve a discrepancy, every element
that could carry a **corrected** value is marked not to be included.

A reading of five published documents — one CPMI report, three euro-area implementation specifications and
one United States format FAQ — with every claim pinned to a page or a heading, a hash and a stated
refutation. It names its publisher because the terms require the source to be stated. It accuses nobody: it is not legal advice, not a complaint, and not a finding about any
payment, bank or jurisdiction. The author's prose is CC BY 4.0 and the code MIT; the short extracts quoted
from the sources stay under their own publishers' terms and are not relicensed here — a reading nobody may
reprint is a reading nobody may check. One of the five reserves reproduction outright, so that source is
described and never quoted, and the register refuses a quotation of it by name.

**Author** `cardigan2894`. **Declaration of interest** none: the author is not a party to any payment, is not
employed by any institution named or implied here, and has no position in any firm the subject matter could
affect. The reading was produced from published documents alone.

**The requirements bite at the end of 2027, and that is why this is worth reading now.** The report sets them
for end-2027 over a two-year transition period between 2025 and 2027, during which they can be treated as
recommendations (p.4), and it encourages the industry to operationalise them by end-2027 to the extent
possible (p.20); the usage guidelines being written inside that window are where the answer to this question
gets fixed, and once the window closes a record of what was open becomes history rather than a question.

## What the requirement obliges

Requirement #10 is titled, in terms, *to identify all persons involved in a cross-border payment in a
standardised and structured way*. In a programme whose stated purpose is to make cross-border payments
traceable, that is the natural place to look for the party a payment came from. Here is what it does.

| id | clause | question | what the document says |
| --- | --- | --- | --- |
| C-01 | Requirement #10, p.17 | Does the requirement whose stated purpose is to identify all persons involved require the origin of the payment? | Its stated solution is a name and a minimum of postal address attributes — country and town name. The origin is not in it, and no requirement in the report names it. |
| C-02 | Table A3.1, pacs.008, pp.35-37 | In the customer credit transfer, is the party who must pay required and the party the claim came from optional? | Debtor and debtor agent carry a minimum of one; ultimate debtor and initiating party carry a minimum of zero, marked use-case dependent. |
| C-03 | Table A3.2, pacs.009, pp.38-39, footnote 5 | In the message with no customer in it, is the origin merely optional or is it excluded? | Excluded. The ultimate debtor's status is *not to be included*, and footnote 5 gives the reason: the figure named is not really a party to the transaction. |
| C-04 | Annex 2 explanatory note, p.24 | Once an optional element is present, what is a party obliged to do with it? | Receive it and pass it on **unchanged**. Capture is optional; propagation is compulsory. |
| C-05 | Table A3.5, camt.029, pp.47-49 | Can the message whose purpose is to resolve a discrepancy carry a corrected value? | No. The correction transaction, the modification details, the resolution-related information and the supplementary data are each marked not to be included. |
| C-06 | Section 1, p.4 | Can any of the above be enforced? | The requirements state of themselves that they are not regulatory requirements and that non-conformance does not cause a payment to be rejected. |
**What these make together.** The party who must pay is required. The party the claim came from is optional
in the customer message and excluded in the interbank one. Anything that does arrive must travel unaltered.
And the one element that could carry a repair is not to be included, in the message whose purpose is to
resolve a discrepancy.

That guarantees **transmission** and forecloses **correction**. It is not an accusation: the report states its
reasoning as it goes, and footnote 5 is candid about why the ultimate debtor is excluded where there is no
customer.

**The claim is narrower than the title invites, and that is on purpose.** Requirement #10 says *identify*, and
a name plus a stated place does identify a person for screening. Identification is not traceability, and the
requirement delivers the first. So the finding is not that the requirement fails its own title — a reader
would be right to reject that — but this: **the programme has a requirement that mandates who a person is,
and none that mandates where a claim came from.**

## What the schemes that implement it do

Requirement #10 defers the rest to use cases, calling the ultimate debtor "payment use case-dependent". Three
euro-area implementation specifications answer what those use cases actually require of it, and the Federal
Reserve's own format questions answer what the United States high-value system does with the same element.

| id | clause | question | what the document says |
| --- | --- | --- | --- |
| C-07 | Section 2.1.1, table 2.44, p.24 | In the euro area's credit transfer guidelines, is the origin of the payment required? | Optional — and treated as an originator reference party: 0..1, with its name capped at 70 characters by the only rule attached to it. |
| C-08 | Section 5.3.4.3, p.713 | What does the euro RTGS operator do with an ultimate debtor that arrives in a payment? | Forwarded and not used. The ultimate debtor is marked ignored-and-forwarded, as are the initiating party and the third intermediary agent. |
| C-09 | Part III, table 164, p.377 | How does the euro RTGS operator classify the ultimate debtor? | Listed under a table headed *other mandatory message usages, but not used by RTGS*, beside the debtor and the debtor agent. |
| C-10 | Section 5.3.4.4, p.748 | Does the interbank message in the euro RTGS carry an ultimate debtor at transaction level? | Absent at transaction level; the only occurrence is nested inside the wrapper's underlying customer transfer, two levels below the transaction. |
| C-11 | Section 2.1.1, table 2.33, p.20 | In the instant credit transfer guidelines, is the origin of the payment required? | Optional, and identically treated: 0..1, the same Originator Reference Party naming, the same 70-character cap. The instant scheme does not narrow what the credit transfer scheme leaves open. |
| C-12 | Format FAQ, ultimate debtor question 1 and the tag {6500} guidance table | In the United States high-value system, does the specification require the party a payment came from to be captured? | The element is the named destination for on-behalf-of text that used to travel free-formatted, in the customer credit transfer only; the page states an address format for it and never says anyone must send it. |
Three things follow, and none of them comes from the CPMI report alone.

**The delegation does not close the gap.** A field the standard makes optional, a scheme makes optional; and
where a scheme does carry it, the operator states in its own specification that it does not use it. No layer
in this stack requires the origin to be obtained.

**The euro RTGS is candid about it**, and this is not a criticism: "other mandatory message usages, but not
used by RTGS" is an accurate description of a settlement system that settles and does not screen. What it
means is that a payment can traverse the largest euro system carrying an ultimate debtor nobody validated.

**The second jurisdiction moves the element rather than requiring it.** The Federal Reserve's format questions
describe the ultimate debtor as where payment on-behalf-of information goes — information that until now
travelled in a free-formatted field — and map the legacy tag onto it in the customer credit transfer only.
They state the postal-address format these parties must use from 16 November 2026, and they state nowhere
that anyone must send the element; what they do ask of a receiver is to pass on what it was sent. That is the
euro area's shape again — nothing requires capture, and what is asked is propagation — with one addition
worth having: the element has a named purpose, and the purpose is carrying information a party already holds
rather than establishing who paid. It is a description and not a quotation, because the site reserves reproduction; the
element-level usage guidelines that could say more sit behind a login and were not read.

## What would refute this

Each finding carries its own refutation in `findings.toml`, and the register refuses a finding that does not.
In the aggregate: a later edition that puts the origin inside the solution of the requirement about
identifying persons; a table in which the ultimate debtor carries a minimum of one; a note permitting a party
to drop an element it received; a resolution message in which any of the four correction elements carries a
status other than *not to be included*; a binding instrument adopting these requirements and enforcing them;
or a United States usage guideline requiring the ultimate debtor to be populated.

**If any of those is true, this note is wrong and should be withdrawn.** A reader who finds one should say so,
and the hash will tell them whether they are reading the same bytes.

## What this does not establish

- **L-01** — Nothing here shows a single payment executed under these requirements. Every finding is a
  reading of a document, not of a payment.
- **L-02** — Nothing here distinguishes a permitted omission from a declined one in practice. A schema that
  permits a field to be empty does not show any implementation leaving it empty.
- **L-03** — The report is dated October 2023 and sets its requirements for the end of 2027 over a transition
  from 2025. A later edition may differ; this register is pinned to one hash rather than to a title.
- **L-04** — Each mirror is one snapshot taken by a third party, and no hash makes it permanent. The
  quotations and page numbers travel in this note so the reading survives losing it.
- **L-05** — The United States source is a FAQ, not the element-level usage guidelines it defers to, and
  those guidelines sit behind a MyStandards login that was not entered. Nothing here states what the Fedwire
  Funds Service validates or rejects. The page also mints a per-request token, so its hash pins content
  rather than a file a reader can re-take unchanged.
- **L-06** — Nothing here reads the United Kingdom. The Bank of England publishes ISO 20022 material as
  consultation papers, a factsheet and change requests, not as element-level usage guidance, so CHAPS is out
  of scope rather than found conforming: the question was not asked of it, and an absent answer is not one.

L-03 is the limit a publisher is most tempted to drop and the one that most needs saying: this reads a
**dated report whose requirements were not yet in force**, by somebody who was not a party to it.

## The sources, and how to check this

| id | artefact | version | terms | sha256 |
| --- | --- | --- | --- | --- |
| `cpmi-final` | Harmonised ISO 20022 data requirements for enhancing cross-border payments — Report to the G20 | October 2023 | `declared-conditional`; limited extracts may be reproduced or translated provided the source is stated | `ab4864893a59197e1f5c2d3ccf4a49ba89d378f7b2890391c82e35bddc3fb2e8` |
| `epc-sct-ig` | SEPA Credit Transfer Scheme - Inter-PSP Implementation Guidelines | EPC115-06, 2025 Version 1.0 | `declared-conditional`; reproduction for non-commercial purposes is authorised with acknowledgement of the source | `9f8b5a93c7374240a55c508f7f22ce494a450a116587f9ccf3ba363111b90f14` |
| `epc-sctinst-ig` | SEPA Instant Credit Transfer Scheme - Inter-PSP Implementation Guidelines | EPC122-16, 2025 Version 1.0 | `declared-conditional`; reproduction for non-commercial purposes is authorised with acknowledgement of the source | `13e2df731abd9ba62d63c033d63db0df69f971b4031f5346d0c1756a776c19ad` |
| `t2-udfs` | T2 User Detailed Functional Specifications, Real-time Gross Settlement System | R2026.NOV | `declared-conditional`; reproduction for educational and non-commercial purposes is permitted provided the source is acknowledged | `355646e1c20b1dbffa59934e9386969cbdefe4a5620dfc986bac561673c9e879` |
| `fedwire-faq` | Fedwire Funds Service ISO 20022 Frequently Asked Questions — Format Frequently Asked Questions | undated live page, pinned to an archive capture because the publisher re-mints a token on every request | `public-unlicensed`: the Terms of Use reserve reproduction except as expressly authorised, and reprinting is authorised for Fed360 articles only, so this page is described and never quoted | `98537701f951a78e462e10d0a7ce1995145504ed2ec345a3844906a3be988131` |

Fetch the document, confirm that hash, and read the page — or, for the FAQ, the heading — each finding
cites. That is the whole of the verification and it needs nothing from this repository; the quotation and the
page number are in every row above, so the reading stays legible even if a document does not. For the FAQ, the
copy to fetch is the archived one named at the foot of this document: that page re-mints a cache token on
every request, so its live bytes differ from fetch to fetch and the frozen capture is the only copy a
reader can reproduce.

None of the five is redistributed here: four carry terms that permit limited extracts with the source
stated, not wholesale copying, and the fifth reserves reproduction outright. A **Wayback Machine** snapshot of
each of the five is named at the foot of this document alongside the register, fetched back and hashed to
the same `sha256` — which is what makes it the same bytes rather than the same title. For the fifth the
snapshot is the pinned object rather than a copy of one, and the register compares a live fetch with it by
content instead of by hash. **A withdrawal is not a refutation**: if a source stops resolving, that is a fact about the
source, dated, and nothing follows from it in either direction.

```sh
python3 tools/check_conformance.py --check     # the register and this note agree
python3 tools/check_conformance.py --control   # every arm fires, by name, on a broken copy
python3 tools/verify_source.py --live          # does each mirror still hold the bytes named above?
python3 tools/verify_locators.py --fetch       # does each page number point at the page it cites?
python3 tools/verify_locators.py --html fedwire-faq=page.html   # and each heading at the phrase it cites?
```

The check joins this note to `findings.toml` in both directions, refuses a source stated without its hash,
and refuses a finding that prints a figure without naming the population it ranges over. The two verifiers go
and look: one compares each mirror's bytes with the hash, saying `UNAVAILABLE` rather than passing when a
route does not resolve; the other downloads the source and resolves every citation against the **printed**
page number, which is not the PDF page index — and, for a source that has no pages, against the heading the
citation names and the phrase the finding says is under it, refusing by name when either is missing.
Everything needed to check the reading is in this note alone — the hash and the page numbers — so the
repository is a convenience, not a requirement.

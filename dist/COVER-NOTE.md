# Cover note — for anyone willing to host or forward this

The attached document, `reading.md`, is a short, sourced reading of one published requirement: whether
the harmonised cross-border payments data model requires the party a payment came from.

**It needs no host, no account and no trust in the author.** Verification is three steps and can be done
by anyone in a few minutes:

1. Fetch the source: the CPMI *Harmonised ISO 20022 data requirements for enhancing cross-border
   payments*, Report to the G20, October 2023, from `bis.org`.
2. Confirm its **sha256** is
   `ab4864893a59197e1f5c2d3ccf4a49ba89d378f7b2890391c82e35bddc3fb2e8`.
3. Open the pages the document cites and read the tables. Every claim names its page.

The document's own hash is in `SHA256SUMS` beside it. If you host it, host those two files together and
publish the hash somewhere it cannot be quietly changed.

## What it is

Every finding is read at source and states what would refute it. The report's own requirements:

- the party who must pay is **required**;
- the party the payment came from is **optional** in the customer credit transfer and **not to be
  included** in the interbank one, with the report's own footnote giving the reason;
- anything that does arrive must travel **unaltered**;
- and in the message built to resolve a discrepancy, every element that could carry a **corrected**
  value is marked not to be included;
- the requirements state of themselves that they are **not** regulatory requirements.

And what the schemes that implement it do with the party a payment came from: the euro credit transfer
guidelines make it **optional** and rename it an *originator reference party*; the euro RTGS marks it
**ignored and forwarded**, listing it under *other mandatory message usages, but not used by RTGS*; and in
the euro RTGS interbank message it is **absent at transaction level**.

## What it is not

- Not a finding about a payment, a bank or a jurisdiction. **It names its publisher, as the terms require,
  and accuses nobody of anything.**
- Not legal advice, and not a complaint.
- Not a claim that any implementation does or does not carry a field — only what the requirement says.
- Not a complete account: it reads a **proposal with a date**, and it says so in its own limits.

## Why it might be worth hosting

A requirement titled *to identify all persons involved in a cross-border payment in a standardised and
structured way* requires a name and a minimum postal address, and requires nowhere the origin of the
claim. The programme mandates **who a person is** and mandates nothing about **where a claim came from**.
That is a narrow observation, it is checkable in ten minutes, and it is not, as far as this reading can
establish, anyone's stated policy.

The document also records that identity is required while origin is not — and that the correction
channel is closed in the message built to carry corrections. Whether that matters is a judgement for a
reader, not for the author.

## If you want to do more than host

Three things need no standing, no legal risk to speak of, and no account:

- **Send it to someone who reads this area.** One informed reader is worth more than a hundred visits.
- **Ask a public-records question.** Drafts for the Federal Reserve Board and the Bank of England are in
  the repository this came from; both authorities accept requests from any person. **Filing under your
  own name is normal and lawful**, and it is the only route to learning *why* the elements were settled
  as they were rather than *that* they were.
- **Respond to a consultation** when one touches this boundary. That is the one route that creates a
  rule rather than complaining about one.

## Licence

Prose: CC BY 4.0. Code, if you take any: MIT. Reuse, quote, mirror, translate — with attribution. A
reading nobody may reprint is a reading nobody may check.

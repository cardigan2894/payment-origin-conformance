"""Grade the conformance register against the note that states it, and against itself.

`conformance/findings.toml` is the home; `conformance/README.md` states it for a reader. Two files
that must agree is exactly the shape this repository has already been bitten by, so the join is
graded in both directions and driven by crafted controls: a finding with no row is registered but
never stated, and a row with no finding is stated but never registered.

WHAT THIS ARM IS FOR, and it is not tidiness. The note is meant to be publishable outside this
repository, where nobody will check it against the file behind it and the reader cannot know which
sentences were read from an artefact and which were remembered. So the register forces three things
at the point of writing:

  * every finding names a SOURCE that is in the file, with its hash, its terms and the day it was
    read, so a reader can re-take the same bytes rather than the same title;
  * every finding states what would REFUTE it, so the note is an argument a reader can break rather
    than a conclusion they must trust;
  * every finding that prints a figure states its POPULATION, which is the one rule this repository
    learned the expensive way -- a number whose denominator can change silently is how a reporting
    change gets read as a market change;
  * every finding names a citation a verifier can resolve -- a page in the clause, or a heading in
    the locator -- because a source that is not a paginated document has no page to cite, and a register
    that knows one citation form is a register about one kind of document.

`limit` is the third block and it is not decoration either: a register with no stated limits reads
as a complete account, and this one is a reading of documents by somebody who was not a party to any
of them.

    python3 tools/check_conformance.py --check
    python3 tools/check_conformance.py --control
"""
from __future__ import annotations

import argparse
import copy
import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "conformance" / "findings.toml"
NOTE = ROOT / "conformance" / "README.md"

# The terms an artefact was read under, carried over from the chronology register because the same
# question -- can this be quoted, or only described -- applies to every artefact either file cites.
TERMS = {"primary", "open", "public-unlicensed", "declared-conditional", "unknown"}
# Two admissible availability states, and the difference is what a reader stands to lose. A MIRRORED source
# names a verified copy on another host, so its claim survives the publisher withdrawing the document. A
# PUBLISHER-ONLY source names no copy: the bytes were hashed when they were read, and if the publisher
# withdraws them the claim they support becomes unverifiable while everything the primary source supports
# still stands. That is a real difference and it is stated per source rather than hidden -- refusing every
# unmirrored source outright would have kept two published scheme specifications out of the register, and a
# register that can only cite documents the Internet Archive happens to hold reports its own convenience as
# a finding.
AVAILABILITY = {"mirrored", "publisher-only"}
# A source must be re-takeable AND re-findable. A hash alone proves identity; it cannot prove availability, so a
# withdrawn or replaced file leaves a reader holding a string that names something they cannot read. These fields
# force the retrieval to be recorded and a third-party copy to be named and verified.
SOURCE_REQUIRED = ("id", "title", "version", "url", "terms", "sha256", "read_on",
                   "http_status", "bytes", "availability")
# Checked separately, not in the tuple above: a field in that tuple is refused as SOURCE-MISSING-FIELD, which
# shadows the arm written for it. Two controls reported the wrong code before this split, which is how the
# shadowing was found -- an arm that fires under another arm's name is an arm whose name means nothing.
# `observed` is deliberately NOT in this tuple: it has its own arm, which reports the precise fault.
# Every finding is read at source, so there is no grade here to make the requirement conditional on --
# a field whose value never varies is a field nobody reads, and this one was also a field that could
# disagree with the note.
FINDING_REQUIRED = ("id", "question", "clause", "claim", "locator", "refuted_by")
LIMIT_REQUIRED = ("id", "text", "retired_by")

# A row of the note's findings table: | C-01 | clause | what the artefact says |
ROW = re.compile(r"^\|\s*(C-\d\d)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|([^|]*)\|\s*$")
# A figure: a digit inside a sentence. The population rule keys on this.
DIGIT = re.compile(r"\d")
# A quotation is not a description. Forty characters inside quote marks is the shortest run a finding
# has to reproduce verbatim to make its point, so that is where the terms rail starts.
QUOTATION = re.compile(r"['\u2018][^'\u2018\u2019]{40,}['\u2019]")
# Two citation forms, because a document with no pages has no page to cite. A finding has to offer
# something a verifier can look for: a page in the clause, or a heading in the locator.
PAGE = re.compile(r"\bp{1,2}\.\d")
ANCHOR = re.compile(r"\banchor:(.*)$")
NO_QUOTE_TERMS = {"public-unlicensed", "unknown"}


def note_rows(text: str) -> dict[str, list[str]]:
    """The note's findings table, by rank, with its cells split.

    Four columns -- rank, clause, question, summary -- and the clause and question are supposed to
    BE the register's, not a paraphrase of them. They were paraphrases when this reader was written, and
    the paraphrase had quietly dropped the message identifiers (`pacs.008`, `pacs.009`, `camt.029`) and a
    footnote number from the locators -- which is the one thing this document cannot afford to lose, since
    its whole claim is that a reader can find the cell. So the columns are compared rather than trusted.
    """
    rows: dict[str, list[str]] = {}
    for line in text.splitlines():
        match = ROW.match(line)
        if match:
            rows[match.group(1)] = [match.group(2).strip(), match.group(3).strip(),
                                    match.group(4).strip()]
    return rows


class Refusal(Exception):
    """A graded defect. The code names the arm so a control can assert which one fired."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def load(path: pathlib.Path = DATA) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _text(entry: dict, field: str) -> str:
    value = entry.get(field)
    return value.strip() if isinstance(value, str) else ""


def _squash(text: str) -> str:
    """Whitespace and quote marks are typography, not content; a needle is compared without them."""
    return re.sub(r"[\s\u2018\u2019\u201c\u201d'\"]+", " ", text).strip().lower()


def grade_sources(data: dict) -> None:
    """Every source is re-takeable: a url, a hash, terms, and the day it was read."""
    sources = data.get("source") or []
    if not sources:
        raise Refusal("NO-SOURCES", "the register cites nothing")
    seen: set[str] = set()
    for source in sources:
        for field in SOURCE_REQUIRED:
            # `bytes` is a number and the rest are prose; a presence check that only understands strings
            # reports a real field as missing, which is how this arm was caught.
            value = source.get(field)
            present = bool(value.strip()) if isinstance(value, str) else value not in (None, "")
            if not present:
                raise Refusal("SOURCE-MISSING-FIELD",
                              f"{source.get('id', '?')} has no `{field}`")
        if source["id"] in seen:
            raise Refusal("DUPLICATE-SOURCE", f"{source['id']} appears twice")
        seen.add(source["id"])
        if source["terms"] not in TERMS:
            raise Refusal("UNKNOWN-TERMS", f"{source['id']} declares terms {source['terms']!r}")
        # A terms VALUE with no notice behind it is an assumption wearing a name. The register already
        # carried that defect once -- three sources labelled `public` while the publisher had granted
        # nothing -- so the value has to be answerable to a notice somebody can read, and that notice is
        # what `terms_note` carries.
        if not _text(source, "terms_note"):
            raise Refusal("SOURCE-WITHOUT-A-TERMS-NOTE",
                          f"{source['id']} declares terms {source['terms']!r} and quotes no notice that "
                          f"would let a reader check it")
        if not re.fullmatch(r"[0-9a-f]{64}", source["sha256"]):
            raise Refusal("SOURCE-WITHOUT-HASH",
                          f"{source['id']}'s sha256 is not a sha256, so it pins no bytes")
        if not re.fullmatch(r"20\d\d-\d\d-\d\d", source["read_on"]):
            raise Refusal("SOURCE-WITHOUT-READ-DATE",
                          f"{source['id']}'s read_on is not a date")
        if not source["url"].startswith("http"):
            raise Refusal("SOURCE-WITHOUT-URL", f"{source['id']}'s url is not a url")
        # The mirror is the availability half. It must be a different host from the source, or it disappears
        # with it, and it must have been fetched and hashed rather than merely linked.
        if not _text(source, "retrieved"):
            raise Refusal("SOURCE-WITHOUT-RETRIEVAL",
                          f"{source['id']} records no retrieval, so nobody can tell when those bytes were seen")
        if source["availability"] not in AVAILABILITY:
            raise Refusal("UNKNOWN-AVAILABILITY",
                          f"{source['id']} declares availability {source['availability']!r}, which is "
                          f"neither {' nor '.join(sorted(AVAILABILITY))}")
        # A page that mints a token from the request time cannot be pinned by a hash of its raw bytes: the
        # hash would name an instant nobody can re-take, which is the defect this register refuses in a
        # field called `verified`. So the source names the volatile line and says how the hash was taken,
        # and a source that does either half alone is refused -- the declaration without the explanation
        # is a licence to normalise silently, and the explanation without the declaration normalises
        # nothing anybody can reproduce.
        marker = _text(source, "volatile")
        if marker:
            if not _text(source, "volatile_note"):
                raise Refusal("VOLATILE-WITHOUT-AN-EXPLANATION",
                              f"{source['id']} declares {marker!r} volatile and does not say what the hash "
                              f"was taken over or how the volatility was measured")
            # The pin must be a copy that does not move, and a capture is frozen: its token never changes,
            # so its bytes ARE reproducible. Measured on this page -- the capture and a live fetch are
            # identical once the token is zeroed, differ as bytes, and the capture hashes stably across
            # fetches. So a volatile source is refused for the OPPOSITE fault to the one this arm first
            # carried: naming no archive at all, which leaves `sha256` describing bytes no reader can
            # obtain twice, and makes the note's "fetch it and confirm the hash" unperformable.
            if source["availability"] != "mirrored":
                raise Refusal("VOLATILE-SOURCE-WITH-NO-STABLE-PIN",
                              f"{source['id']} declares bytes that change on every request and names no "
                              f"archived copy, so the hash it records is one a reader cannot reproduce by "
                              f"fetching the publisher's own page")
        if source["availability"] == "publisher-only":
            # No mirror, and no pretence of one. Declaring an archive nobody has fetched is worse than
            # declaring none, so the mirror fields must be absent rather than empty.
            for field in ("mirror", "mirror_sha256_verified"):
                if _text(source, field):
                    raise Refusal("PUBLISHER-ONLY-WITH-A-MIRROR",
                                  f"{source['id']} declares publisher-only availability and also names "
                                  f"`{field}`; a source is one thing or the other")
            if not _text(source, "not_archived_reason"):
                raise Refusal("PUBLISHER-ONLY-WITHOUT-A-REASON",
                              f"{source['id']} says it is not archived and does not say why")
            continue
        mirror_host = re.sub(r"^[a-z][a-z0-9+.\-]*://", "", source["mirror"]).split("/")[0]
        url_host = re.sub(r"^[a-z][a-z0-9+.\-]*://", "", source["url"]).split("/")[0]
        # A mirror must be an absolute URL before its host can be compared with anything: the host is read by
        # splitting on '/', and on a mirror without a scheme that index does not exist. The gate died with an
        # IndexError instead of refusing, and `https:///x` -- an empty host -- slipped past the same-host arm
        # entirely because '' is not 'bis.org'.
        if not source["mirror"].startswith("http") or not mirror_host:
            raise Refusal("MIRROR-NOT-A-URL",
                          f"{source['id']}'s mirror is {source['mirror']!r}, which is not an absolute "
                          f"URL with a host")
        if mirror_host == url_host:
            raise Refusal("MIRROR-ON-THE-SAME-HOST",
                          f"{source['id']}'s mirror is on the publisher's own host, so it fails with the source")
        if not _text(source, "mirror_sha256_verified"):
            raise Refusal("MIRROR-NOT-VERIFIED",
                          f"{source['id']}'s mirror has never been fetched and hashed")
        # And it must name WHEN. A bare `yes` records a belief; a timestamp records an event and can be
        # re-run against the same mirror to see whether it still holds. `tools/verify_source.py` is what
        # a reader runs to reproduce it, which is what stops this field from being an assertion.
        # A DATE is the resolution this needs, and the finer one is a disclosure. The field says "somebody
        # fetched this and it matched" -- a day answers that; a minute also answers "what hours was the
        # author awake", which is a question no reader is asking.
        if not re.fullmatch(r"20\d\d-\d\d-\d\d", source["mirror_sha256_verified"]):
            raise Refusal("MIRROR-VERIFIED-WITHOUT-DATE",
                          f"{source['id']}'s mirror_sha256_verified is "
                          f"{source['mirror_sha256_verified']!r}, which is not a date, so it names no "
                          f"occasion anybody could re-run")


def grade_findings(data: dict) -> None:
    """Every finding names its source, its refutation, and the population of any figure it prints."""
    findings = data.get("finding") or []
    if not findings:
        raise Refusal("NO-FINDINGS", "the register states no finding")
    source_terms = {s["id"]: s["terms"] for s in data.get("source") or []}
    sources = set(source_terms)
    seen: set[str] = set()
    for finding in findings:
        for field in FINDING_REQUIRED:
            if not _text(finding, field):
                raise Refusal("FINDING-MISSING-FIELD",
                              f"{finding.get('id', '?')} has no `{field}`")
        if finding["id"] in seen:
            raise Refusal("DUPLICATE-FINDING", f"{finding['id']} appears twice")
        seen.add(finding["id"])
        cited = finding["locator"].split()[0]
        if cited not in sources:
            raise Refusal("FINDING-CITES-UNKNOWN-SOURCE",
                          f"{finding['id']} locates itself in {cited!r}, which is in no `[[source]]`")
        # The terms rail, and it grades the register against itself. A source the publisher served with
        # no licence may be described, never reproduced, and `observed` is the one field where this
        # register reproduces anything. Three sources here were recorded `public-unlicensed` while all
        # three were quoted verbatim in that field, and nothing refused it: the grade said "no licence"
        # and the arm read the grade and not what the finding did with it.
        if source_terms[cited] in NO_QUOTE_TERMS and QUOTATION.search(_text(finding, "observed")):
            raise Refusal("QUOTED-UNDER-TERMS-THAT-FORBID-QUOTING",
                          f"{finding['id']} quotes {cited}, whose terms ({source_terms[cited]}) permit "
                          f"description and not reproduction")
        # Every finding carries an observation and a needle, unconditionally. Both were conditional on a
        # `grade` field, and every finding here is read at source -- so the condition exempted nothing while
        # making the requirement look optional. A field whose value never varies is a field nobody reads,
        # and this one could also disagree with the note; both faults are gone with the field.
        if not _text(finding, "observed"):
            raise Refusal("FINDING-WITHOUT-OBSERVATION",
                          f"{finding['id']} states a finding and records nothing observed")
        # A page number is a claim about content, and it can be checked against content. Every locator in
        # this register was once taken from the document's table of contents, and five of the six pointed
        # at the wrong page. So a finding names a needle that has to be findable where it points, and
        # `tools/verify_locators.py` goes and looks.
        needle = _text(finding, "locator_quote")
        if not needle:
            raise Refusal("FINDING-WITHOUT-LOCATOR-QUOTE",
                          f"{finding['id']} names a page and no string that must be on it, so the "
                          f"page is unchecked")
        if _squash(needle) not in _squash(_text(finding, "observed")):
            raise Refusal("LOCATOR-QUOTE-NOT-IN-OBSERVED",
                          f"{finding['id']}'s locator_quote is not part of what it quotes, so the "
                          f"needle would check a sentence the finding does not make")
        # And the citation must have a form anything can resolve. The register knew one form -- a page
        # range in the clause -- so a source that is not a paginated document could not be cited at a
        # grade at all. That is what kept a second jurisdiction out of a reading whose claim is about a
        # practice, not about Europe. Both forms are checked here, in the file every verifier is driven
        # from, because a locator neither form can parse is a citation no reader can follow.
        anchor = ANCHOR.search(_text(finding, "locator"))
        if anchor and not anchor.group(1).strip():
            raise Refusal("ANCHOR-WITHOUT-A-HEADING",
                          f"{finding['id']} cites an anchor and names no heading, so there is nothing "
                          f"for a verifier to look for")
        if not anchor and not PAGE.search(_text(finding, "clause")):
            raise Refusal("LOCATOR-WITHOUT-A-RESOLVABLE-FORM",
                          f"{finding['id']} is cited at {_text(finding, 'clause')!r} in "
                          f"{_text(finding, 'locator')!r}, which offers neither a page number nor an "
                          f"anchor heading; a citation nothing can resolve is not a citation")
        # The population rule, and it is the one that cost real money to learn. It keys on the CLAIM
        # and the OBSERVATION together: the first cut of this arm read `claim` alone, and on the
        # shipped register it could not fire -- every claim states its obligations in words ("a
        # minimum of one") while the brackets that carry the figure sit in the observation. An arm
        # that cannot fire is the green this repository keeps recording, so it was widened rather
        # than left dormant, and the control below was pointed at a finding whose observation
        # prints one.
        if DIGIT.search(_text(finding, "claim") + " " + _text(finding, "observed")) \
                and not _text(finding, "population"):
            raise Refusal("FIGURE-WITHOUT-POPULATION",
                          f"{finding['id']} prints a figure and names no population")


def grade_limits(data: dict) -> None:
    """A register that states no limit reads as a complete account."""
    limits = data.get("limit") or []
    if not limits:
        raise Refusal("NO-LIMITS", "the register states what it does not establish nowhere")
    for limit in limits:
        for field in LIMIT_REQUIRED:
            if not _text(limit, field):
                raise Refusal("LIMIT-MISSING-FIELD", f"{limit.get('id', '?')} has no `{field}`")


def note_ranks(text: str) -> list[str]:
    return [m.group(1) for m in (ROW.match(line) for line in text.splitlines()) if m]


def grade_durability(text: str) -> None:
    """The note must say what a missing source means.

    A record that goes silent when its source disappears invites the absence to be read as evidence -- as a
    refutation, or as a confirmation. The note carries the sentence; this grades that it is still there. It
    used to be a whole section of its own, which was a third of the document devoted to the document; the
    requirement is the sentence, not the section.
    """
    if "not a refutation" not in re.sub(r"\s+", " ", text.lower()):
        raise Refusal("NOTE-DOES-NOT-SAY-WHAT-A-WITHDRAWAL-MEANS",
                      "the note never tells the reader that a source going missing is neither a refutation "
                      "nor a confirmation, so an absence could be read as either")


def grade_unarchived(data: dict, text: str) -> None:
    """A source with no archive must be flagged to the reader, not merely recorded in the register.

    The difference between a mirrored source and a publisher-only one is exactly what a reader loses if the
    publisher withdraws the document, and only the note can tell them. Registering `availability =
    "publisher-only"` while the note reads as though everything is archived would put the distinction where
    nobody looks.
    """
    for source in data.get("source") or []:
        if source.get("availability") != "publisher-only":
            continue
        # The flag has to sit on THIS source's row, not somewhere in the note. The note-wide check that was
        # here first let one unarchived source answer for another: the moment the register carried two, the
        # control stopped firing, because the sentence the arm wanted was already there -- about a different
        # document. A note that says "one of these is not archived" while a second one silently joins it is
        # exactly the state this arm exists to refuse, and it graded as clean.
        row = re.compile(rf"^\|\s*`{re.escape(source['id'])}`\s*\|")
        stated = [line for line in text.splitlines() if row.match(line)]
        if not stated:
            raise Refusal("UNARCHIVED-SOURCE-NOT-NAMED",
                          f"{source['id']} is unarchived and the note never names it in a source row")
        # It must use the register's own word for the state, so the note and the register cannot drift into
        # describing the same source differently.
        if not any("publisher-only" in line.lower() for line in stated):
            raise Refusal("NOTE-DOES-NOT-FLAG-UNARCHIVED-SOURCE",
                          f"{source['id']} names no archive and its row in the note does not say so")


def grade_note_columns(data: dict, text: str) -> None:
    """The published table must be a projection of the register, not a paraphrase of it.

    The clause and the question are the two cells a hostile reader uses first: they say where to look and
    what was asked. A summary column may condense, because a summary is visibly a summary. These two may
    not, because they read as quotations of the graded record.
    """
    rows = note_rows(text)
    # The stricter row pattern is only safe if a row it cannot parse is refused rather than skipped. A
    # mangled row would otherwise vanish: the finding it carried would look merely unstated, and a row for
    # a finding that does not exist would disappear entirely. So anything that starts like a row must BE a
    # row, with all five cells.
    for line in text.splitlines():
        if re.match(r"^\|\s*C-\d\d", line) and not ROW.match(line):
            raise Refusal("NOTE-ROW-MALFORMED",
                          f"a findings row has the wrong number of cells: {line.strip()[:70]!r}; the "
                          f"table is | rank | clause | question | summary | grade |")
    for finding in data["finding"]:
        cells = rows.get(finding["id"])
        if cells is None:
            continue  # absence is FINDING-NOT-STATED's job, not this arm's
        clause, question, summary = cells
        if clause != finding["clause"]:
            raise Refusal("ROW-CLAUSE-DOES-NOT-MATCH-REGISTER",
                          f"{finding['id']} is published at {clause!r} and graded at "
                          f"{finding['clause']!r}; the note is telling a reader to look somewhere "
                          f"other than where the finding was read")
        if question != finding["question"]:
            raise Refusal("ROW-QUESTION-DOES-NOT-MATCH-REGISTER",
                          f"{finding['id']} is published as asking {question!r} and graded on "
                          f"{finding['question']!r}")
        # A summary may condense but it may not INVENT. Every figure it prints has to exist in the
        # graded record for that finding; otherwise the published table carries an observation nobody
        # made, in the one column a reader skims.
        graded = " ".join(str(finding.get(k, "")) for k in
                          ("question", "clause", "claim", "observed", "population", "refuted_by"))
        invented = [n for n in re.findall(r"\d+", summary) if n not in graded]
        if invented:
            raise Refusal("NOTE-ROW-INVENTS-A-FIGURE",
                          f"{finding['id']}'s published summary prints {invented}, which appear nowhere "
                          f"in the graded finding")


def grade_note(data: dict, text: str) -> None:
    """Both directions: every finding has a row, every row has a finding."""
    stated, rows = set(note_ranks(text)), set()
    for rank in note_ranks(text):
        if rank in rows:
            raise Refusal("DUPLICATE-NOTE-ROW", f"{rank} is stated twice")
        rows.add(rank)
    registered = {f["id"] for f in data["finding"]}
    missing = sorted(registered - rows)
    if missing:
        raise Refusal("FINDING-NOT-STATED",
                      f"{missing} are registered and carry no row in the note")
    orphan = sorted(rows - registered)
    if orphan:
        raise Refusal("ROW-NOT-REGISTERED",
                      f"{orphan} are stated in the note and are in no finding")
    # The note must carry the hash, not just the title: a title does not pin bytes.
    for source in data["source"]:
        if source["sha256"] not in text:
            raise Refusal("NOTE-DOES-NOT-PIN-THE-HASH",
                          f"the note states {source['id']} without its sha256")
    for limit in data["limit"]:
        if limit["id"] not in text:
            raise Refusal("LIMIT-NOT-STATED", f"{limit['id']} is registered and not stated")
    grade_note_columns(data, text)
    grade_unarchived(data, text)
    grade_durability(text)
    # Last, so an arm that already owns a doctored note keeps its own refusal rather than being
    # shadowed by this one: every source row a missing source also removes is that arm's case first.
    grade_note_source_terms(data, text)
    grade_note_availability(data, text)


def grade_note_availability(data: dict, text: str) -> None:
    """The note may not call a source unarchived while the register names a capture of it.

    Not hypothetical: the note said the fifth source was "publisher-only" and named no mirror, after the
    register had already moved that source to a mirrored capture. `--check` passed, because nothing graded
    the one sentence a reader would use to decide which copy to fetch -- and the generated appendix went on
    to name the mirror the prose said did not exist, in the same document.
    """
    if "publisher-only" not in text:
        return
    if any(s.get("availability") == "publisher-only" for s in data.get("source") or []):
        return
    raise Refusal("NOTE-CLAIMS-AN-UNARCHIVED-SOURCE",
                  "the note tells a reader a source is publisher-only, and the register archives every "
                  "one of its sources; a reader following that sentence would not fetch the pinned copy")


def grade_note_source_terms(data: dict, text: str) -> None:
    """The note's source table must state the terms the register grades, not a friendlier paraphrase.

    This cell is hand-written, and it drifted in the one direction nothing was looking: the register
    recorded `public-unlicensed` while the note told a reader the sources were `public`. A reader checks
    this cell before deciding whether they may reprint the reading, so it is the last cell that may
    disagree with the record.
    """
    for source in data["source"]:
        row = re.compile(rf"^\|\s*`{re.escape(source['id'])}`\s*\|")
        stated = [line for line in text.splitlines() if row.match(line)]
        if not stated:
            raise Refusal("NOTE-DOES-NOT-STATE-THE-SOURCE",
                          f"the note carries no source row for {source['id']}")
        if not any(source["terms"] in line for line in stated):
            raise Refusal("NOTE-RESTATES-TERMS-IT-DOES-NOT-HOLD",
                          f"the note states {source['id']} under terms other than the registered "
                          f"{source['terms']!r}")
        # And the hash must be on THAT row. NOTE-DOES-NOT-PIN-THE-HASH asks only whether the digest occurs
        # somewhere in the document, so once the appendix repeats the table a stale hand-typed row hides
        # behind the generated copy -- and that is not hypothetical: this row carried a superseded hash
        # until a test, not an arm, noticed. An arm satisfied by one occurrence checks one occurrence.
        if not any(source["sha256"] in line for line in stated):
            raise Refusal("NOTE-ROW-CARRIES-A-HASH-THE-REGISTER-DOES-NOT-HOLD",
                          f"{source['id']}'s own row does not carry the registered sha256")


def grade(data: dict) -> None:
    grade_sources(data)
    grade_findings(data)
    grade_limits(data)


def control(data: dict) -> int:
    """Drive every arm against a broken copy, and refuse to pass unless each fires by name."""
    text = NOTE.read_text(encoding="utf-8")
    cases: list[tuple[str, callable]] = []

    def mutated(mutate):
        def run():
            broken = copy.deepcopy(data)
            mutate(broken)
            grade(broken)
            grade_note(broken, text)
        return run

    cases.append(("NO-SOURCES", mutated(lambda d: d.update(source=[]))))
    cases.append(("SOURCE-MISSING-FIELD", mutated(lambda d: d["source"][0].pop("sha256"))))
    cases.append(("SOURCE-WITHOUT-HASH", mutated(lambda d: d["source"][0].update(sha256="abc"))))
    cases.append(("SOURCE-WITHOUT-READ-DATE",
                  mutated(lambda d: d["source"][0].update(read_on="recently"))))
    cases.append(("UNKNOWN-TERMS", mutated(lambda d: d["source"][0].update(terms="borrowed"))))
    cases.append(("SOURCE-WITHOUT-A-TERMS-NOTE", mutated(lambda d: d["source"][0].pop("terms_note"))))
    cases.append(("NO-FINDINGS", mutated(lambda d: d.update(finding=[]))))
    cases.append(("FINDING-MISSING-FIELD", mutated(lambda d: d["finding"][0].pop("refuted_by"))))
    cases.append(("FINDING-CITES-UNKNOWN-SOURCE",
                  mutated(lambda d: d["finding"][0].update(locator="elsewhere p.1"))))
    cases.append(("FINDING-WITHOUT-LOCATOR-QUOTE",
                  mutated(lambda d: d["finding"][0].pop("locator_quote"))))
    cases.append(("LOCATOR-QUOTE-NOT-IN-OBSERVED",
                  mutated(lambda d: d["finding"][0].update(locator_quote="a sentence this finding never quotes"))))
    cases.append(("ANCHOR-WITHOUT-A-HEADING",
                  mutated(lambda d: d["finding"][-1].update(locator="fedwire-faq anchor:   "))))
    # The defect this arm was written for: a citation in a form nothing can resolve. A clause with no page
    # and a locator with no heading is a finding a reader cannot follow to anything.
    cases.append(("LOCATOR-WITHOUT-A-RESOLVABLE-FORM",
                  mutated(lambda d: d["finding"][0].update(clause="Section 1, opening", locator="cpmi-final"))))
    cases.append(("VOLATILE-WITHOUT-AN-EXPLANATION",
                  mutated(lambda d: next(s for s in d["source"] if s.get("volatile")).pop("volatile_note"))))
    cases.append(("VOLATILE-SOURCE-WITH-NO-STABLE-PIN",
                  mutated(lambda d: next(s for s in d["source"] if s.get("volatile"))
                          .update(availability="publisher-only"))))
    cases.append(("FINDING-WITHOUT-OBSERVATION",
                  mutated(lambda d: d["finding"][0].update(observed=""))))
    cases.append(("FIGURE-WITHOUT-POPULATION",
                  mutated(lambda d: d["finding"][1].update(population=""))))
    cases.append(("QUOTED-UNDER-TERMS-THAT-FORBID-QUOTING",
                  mutated(lambda d: next(s for s in d["source"] if s["id"] == "epc-sct-ig")
                          .update(terms="public-unlicensed"))))
    cases.append(("DUPLICATE-FINDING",
                  mutated(lambda d: d["finding"][1].update(id=d["finding"][0]["id"]))))
    cases.append(("MIRROR-ON-THE-SAME-HOST",
                  mutated(lambda d: d["source"][0].update(mirror="https://www.bis.org/x.pdf"))))
    cases.append(("MIRROR-NOT-A-URL",
                  mutated(lambda d: d["source"][0].update(mirror="web.archive.org/x"))))
    cases.append(("MIRROR-NOT-VERIFIED",
                  mutated(lambda d: d["source"][0].update(mirror_sha256_verified=""))))
    cases.append(("MIRROR-VERIFIED-WITHOUT-DATE",
                  mutated(lambda d: d["source"][0].update(mirror_sha256_verified="yes"))))
    cases.append(("SOURCE-WITHOUT-RETRIEVAL",
                  mutated(lambda d: d["source"][0].pop("retrieved"))))
    cases.append(("NO-LIMITS", mutated(lambda d: d.update(limit=[]))))
    cases.append(("LIMIT-MISSING-FIELD", mutated(lambda d: d["limit"][0].pop("retired_by"))))

    failed = 0
    for expected, run in cases:
        try:
            run()
        except Refusal as refusal:
            if refusal.code != expected:
                print(f"control: {expected} was refused as {refusal.code}", file=sys.stderr)
                failed += 1
        else:
            print(f"control: {expected} was NOT refused", file=sys.stderr)
            failed += 1

    # The note arms are driven through the shipped data with a doctored note. The two durability arms get
    # their own doctoring: one removes the section, the other removes every line in it that names a
    # withdrawal, which is the realistic way this statement disappears -- by being edited down rather
    # than by being deleted outright.
    def with_invented_figure(note: str) -> str:
        """Put a number in a summary cell that the graded finding does not contain."""
        out = []
        for line in note.splitlines():
            if ROW.match(line) and " 37 " not in line:
                cells = line.split("|")
                cells[4] = cells[4].rstrip() + " 37 of them."
                line = "|".join(cells)
            out.append(line)
        return "\n".join(out)

    note_cases = [
        ("FINDING-NOT-STATED",
         "\n".join(l for l in text.splitlines() if not ROW.match(l))),
        ("ROW-NOT-REGISTERED",
         text + "\n| C-99 | an invented clause | an invented question | a claim no finding carries |\n"),
        ("NOTE-DOES-NOT-PIN-THE-HASH",
         text.replace(data["source"][0]["sha256"], "0" * 64)),
        ("LIMIT-NOT-STATED",
         text.replace(data["limit"][0]["id"], "L-nothing")),
        ("ROW-CLAUSE-DOES-NOT-MATCH-REGISTER",
         text.replace(f"| {data['finding'][0]['id']} | {data['finding'][0]['clause']} |",
                      f"| {data['finding'][0]['id']} | somewhere else entirely, p.99 |")),
        ("ROW-QUESTION-DOES-NOT-MATCH-REGISTER",
         text.replace(f"| {data['finding'][0]['question']} |",
                      "| Does the requirement require nothing at all, as was hoped? |")),
        ("NOTE-ROW-INVENTS-A-FIGURE", with_invented_figure(text)),
        ("NOTE-RESTATES-TERMS-IT-DOES-NOT-HOLD", text.replace("declared-conditional", "public", 1)),
        # The true digest is appended so the document-wide arm stays satisfied and only the row-scoped one
        # can fire: a control that proves two arms at once proves neither.
        ("NOTE-ROW-CARRIES-A-HASH-THE-REGISTER-DOES-NOT-HOLD",
         text.replace(data["source"][0]["sha256"], "0" * 64) + "\n" + data["source"][0]["sha256"] + "\n"),
        ("NOTE-CLAIMS-AN-UNARCHIVED-SOURCE", text + "\n\nThis source is publisher-only.\n"),
        ("NOTE-ROW-MALFORMED", text + "\n| C-99 | invented | nothing |\n"),
        ("NOTE-DOES-NOT-SAY-WHAT-A-WITHDRAWAL-MEANS", text.replace("not a refutation", "a fact")),
    ]

    # The register now carries one publisher-only source, so these arms have a live population as well as
    # a constructed one. The controls still CONSTRUCT theirs -- from a mirrored source -- so that the arm
    # keeps a case to fire on even if the shipped register becomes fully archived again. An arm whose only
    # population is the current data goes dormant the day the data changes.
    def publisher_only(broken: dict, ident: str = "cpmi-final") -> None:
        source = next(s for s in broken["source"] if s["id"] == ident)
        for field in ("mirror", "mirror_sha256_verified", "mirror_bytes"):
            source.pop(field, None)
        source["availability"] = "publisher-only"
        source["not_archived_reason"] = "a control made this source unarchived"

    cross_cases = [
        ("UNARCHIVED-SOURCE-NOT-NAMED",
         lambda d: publisher_only(d), lambda n: n.replace("cpmi-final", "an unnamed source")),
        # No note doctoring here: the shipped note legitimately never says "publisher-only", because no
        # source is one. Making a source publisher-only is enough to make the arm fire, and that is the
        # real-world case -- the register changes and the note has not caught up yet.
        ("NOTE-DOES-NOT-FLAG-UNARCHIVED-SOURCE", lambda d: publisher_only(d), None),
    ]
    for expected, mutate_data, mutate_note in cross_cases:
        broken = copy.deepcopy(data)
        mutate_data(broken)
        doctored = text if mutate_note is None else mutate_note(text)
        if mutate_note is not None and doctored == text:
            print(f"control: {expected} doctored nothing, so it proves nothing", file=sys.stderr)
            failed += 1
            continue
        try:
            grade_note(broken, doctored)
        except Refusal as refusal:
            if refusal.code != expected:
                print(f"control: {expected} was refused as {refusal.code}", file=sys.stderr)
                failed += 1
        else:
            print(f"control: {expected} was NOT refused", file=sys.stderr)
            failed += 1

    for expected, doctored in note_cases:
        if doctored == text:
            # A control whose doctoring changed nothing tests nothing, and would report a passing arm
            # that never ran. This is the same defect the arms exist to catch, aimed at the controls.
            print(f"control: {expected} doctored nothing, so it proves nothing", file=sys.stderr)
            failed += 1
            continue
        try:
            grade_note(data, doctored)
        except Refusal as refusal:
            if refusal.code != expected:
                print(f"control: {expected} was refused as {refusal.code}", file=sys.stderr)
                failed += 1
        else:
            print(f"control: {expected} was NOT refused", file=sys.stderr)
            failed += 1

    total = len(cases) + len(note_cases) + len(cross_cases)
    if failed:
        print(f"conformance control: {failed} of {total} crafted inputs were not refused by name",
              file=sys.stderr)
        return 1
    print(f"conformance control: {total}/{total} crafted inputs refused, each by the arm it was "
          f"built for", file=sys.stderr)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="grade the register and the note against each other")
    ap.add_argument("--control", action="store_true",
                    help="drive every arm against a broken copy and require each to fire by name")
    ap.add_argument("--data", default=str(DATA))
    args = ap.parse_args()

    data = load(pathlib.Path(args.data))
    if args.control:
        return control(data)
    try:
        grade(data)
        grade_note(data, NOTE.read_text(encoding="utf-8"))
    except Refusal as refusal:
        print(f"conformance: {refusal}", file=sys.stderr)
        return 1
    findings = data["finding"]
    limits = data["limit"]
    print(f"conformance: clean -- {len(findings)} finding(s) over {len(data['source'])} source(s), "
          f"{len(limits)} stated limit(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

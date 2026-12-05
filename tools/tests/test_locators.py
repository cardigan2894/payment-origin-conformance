"""The locator check has to parse the clause forms this register actually uses.

Every finding cites a page the way a reader would say it out loud -- `p.17`, `pp.35-37`, `pp.38-39,
footnote 5`, `Section 1, p.4` -- and the checker turns that into a page range. If the parser is wrong the
check is worse than absent: it would report a locator as resolved because it searched page 3 of a clause
that meant page 47. These tests pin the parse, not the document.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
SCRIPT = REPO / "tools" / "verify_locators.py"

spec = importlib.util.spec_from_file_location("verify_locators", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AClauseYieldsARange(unittest.TestCase):
    def span(self, clause: str) -> tuple[int, int] | None:
        match = mod.RANGE.search(clause)
        if not match:
            return None
        first = int(match.group(1))
        return first, int(match.group(2) or first)

    def test_a_single_page(self):
        self.assertEqual(self.span("Requirement #10, p.17"), (17, 17))

    def test_a_range(self):
        self.assertEqual(self.span("Table A3.1, pacs.008, pp.35-37"), (35, 37))

    def test_an_en_dash_range(self):
        self.assertEqual(self.span("Table A3.1, pp.35\u201337"), (35, 37))

    def test_trailing_prose_after_the_range_does_not_confuse_it(self):
        # `footnote 5` follows the page range and contains a digit. A parser that grabbed any number would
        # turn pp.38-39 into page 5, which is a locator that resolves to a page nobody cited.
        self.assertEqual(self.span("Table A3.2, pacs.009, pp.38-39, footnote 5"), (38, 39))

    def test_a_section_prefix_is_ignored(self):
        self.assertEqual(self.span("Section 1, p.4"), (4, 4))

    def test_a_clause_with_no_page_yields_nothing(self):
        self.assertIsNone(self.span("the whole report"))


class TextIsComparedAsContentNotTypography(unittest.TestCase):
    def test_curly_quotes_and_run_together_whitespace_do_not_change_a_match(self):
        self.assertEqual(mod.squash("The  \u201cUltimate Debtor\u201d\nis  not"),
                         mod.squash('the "ultimate debtor" is not'))

    def test_a_token_broken_by_a_line_wrap_still_matches(self):
        # A real locator was reported missing because the XML path wrapped: `/UndrlygCstmrCdtTrf/` then
        # `UltmtDbtr/Nm`. Normalising whitespace to one space put a space inside the path. A needle with no
        # spaces is a token, and the only thing that can happen to a token in extraction is a line break.
        page = "Ultimate debtor name\n/Document/FICdtTrf/CdtTrfTxInf/UndrlygCstmrCdtTrf/\nUltmtDbtr/Nm"
        self.assertTrue(mod.contains("undrlygcstmrcdttrf/ultmtdbtr", page))

    def test_prose_needles_do_not_match_across_a_gap(self):
        # The token rule must not leak into prose: "party to the" has no business matching a page that says
        # "party ... to the" with something in between.
        page = "the ultimate party is not, on this reading, to the transaction a party"
        self.assertFalse(mod.contains("party is not to the transaction", page))

    def test_a_needle_spanning_a_line_break_still_matches(self):
        # This is the case that matters: pdftotext breaks a sentence wherever the page does, so a needle
        # chosen from the document's wording has to survive the break or every locator fails for the
        # wrong reason.
        page = "must be able to receive\nand pass on the information\nunchanged along the chain"
        self.assertIn(mod.squash("pass on the information unchanged"), mod.squash(page))


class AnAnchorIsACitationForADocumentWithNoPages(unittest.TestCase):
    """A source that is not a PDF has no page 24, so a page range cannot cite it.

    The register cites one such source by heading. The check has two halves -- the heading the citation
    points at, and the locator_quote that has to still be under it -- and each half refuses BY NAME. A
    check that skipped an anchor it could not resolve would report a citation nobody checked as resolved,
    which is the defect this arm exists to close; so the tests feed it copies that are missing exactly one
    half and assert the code, not merely that something failed.
    """

    FINDING = {"id": "C-99", "locator": "some-faq anchor:Ultimate Creditor and Ultimate Debtor Questions",
               "locator_quote": "currently provided in a free-formatted field"}
    DOCUMENT = ("<h2>Ultimate Creditor and Ultimate Debtor Questions</h2>\n"
                "<p>information that is currently provided in a free-formatted field</p>")

    def _code(self, finding: dict, document: str) -> str:
        with self.assertRaises(mod.AnchorRefusal) as caught:
            mod.resolve_anchor(finding, document)
        return caught.exception.code

    def test_the_heading_is_read_out_of_the_locator(self):
        self.assertEqual(mod.anchor_heading(self.FINDING["locator"]),
                         "Ultimate Creditor and Ultimate Debtor Questions")

    def test_a_page_locator_is_not_an_anchor(self):
        self.assertIsNone(mod.anchor_heading("cpmi-final p.17"))

    def test_an_anchor_with_no_heading_parses_to_empty_not_to_nothing(self):
        # Empty and None are different defects: an absent heading, and a locator that is not an anchor at
        # all. Folding them together would report the wrong code for whichever one occurred.
        self.assertEqual(mod.anchor_heading("some-faq anchor:"), "")

    def test_a_copy_carrying_both_halves_resolves(self):
        mod.resolve_anchor(self.FINDING, self.DOCUMENT)

    def test_a_copy_missing_the_quote_is_refused_by_name(self):
        # The doctored copy still has the heading -- an edit that rewrites the answer under an unchanged
        # heading is exactly what a heading-only check would pass, and it is the realistic way this rots.
        broken = self.DOCUMENT.replace("currently provided in a free-formatted field", "something else")
        self.assertEqual(self._code(self.FINDING, broken), "ANCHOR-QUOTE-NOT-FOUND")

    def test_a_copy_missing_the_heading_is_refused_by_name(self):
        broken = self.DOCUMENT.replace("Ultimate Creditor and Ultimate Debtor Questions", "Other Questions")
        self.assertEqual(self._code(self.FINDING, broken), "ANCHOR-HEADING-NOT-FOUND")

    def test_an_anchor_without_a_heading_is_refused_by_name(self):
        self.assertEqual(self._code(dict(self.FINDING, locator="some-faq anchor:"),
                                    self.DOCUMENT), "ANCHOR-WITHOUT-A-HEADING")

    def test_an_anchor_without_a_quote_is_refused_by_name(self):
        self.assertEqual(self._code(dict(self.FINDING, locator_quote=""), self.DOCUMENT),
                         "ANCHOR-WITHOUT-A-LOCATOR-QUOTE")

    def test_an_empty_document_is_refused_rather_than_skipped(self):
        # The fail-closed case: no bytes at all. It must refuse, not pass and not skip.
        self.assertEqual(self._code(self.FINDING, ""), "ANCHOR-HEADING-NOT-FOUND")


class APopulationFigureIsCheckedAgainstTheDocument(unittest.TestCase):
    """The register printed "the nine message tables in Annex 3" where the report names thirteen.

    The arm that reads populations asked only whether one was named, so a named population carrying an
    untrue count passed. A count of a document's own tables is checkable, so these tests pin it.
    """

    PAGE = "Table A3.1: pacs.008\nTable A3.2: pacs.009\nTable A3.9: pain.013\nTable A3.10: pain.014"

    def test_the_count_is_of_distinct_tables_not_of_mentions(self):
        pages = {1: self.PAGE, 2: "see also Table A3.1 and Table A3.2"}
        self.assertEqual(mod.annex_table_count(pages), 4)

    def _findings(self, population: str) -> list[dict]:
        return [{"id": "C-04", "population": population}]

    def _verdict(self, population: str) -> int:
        pages = {"cpmi-final": ({1: self.PAGE}, {})}
        with contextlib.redirect_stdout(io.StringIO()):
            return mod.check_populations(self._findings(population), pages)

    def test_a_true_figure_passes(self):
        self.assertEqual(self._verdict("every element it leaves optional, across the four message "
                                       "tables in Annex 3"), 0)

    def test_the_wrong_figure_is_refused(self):
        # Exactly the defect: the report names four of them and the population says nine.
        self.assertEqual(self._verdict("every element it leaves optional, across the nine message "
                                       "tables in Annex 3"), 1)

    def test_a_population_that_counts_nothing_else_is_ignored(self):
        self.assertEqual(self._verdict("the element rows of Table A3.2"), 0)


if __name__ == "__main__":
    unittest.main()

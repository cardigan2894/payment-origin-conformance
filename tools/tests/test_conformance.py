"""The conformance register must still refuse what it was built to refuse.

`tools/check_conformance.py --check` proves the shipped register is clean. That is half a claim: an
arm that has never fired may be an arm that cannot fire, and this file's own construction produced
exactly that -- two arms were dormant until the crafted controls were run, one because a required
field refused the input first and one because the figure rule keyed on a field where no figure was
printed. So this module drives the arms again under the suite, and it asserts the two defects that
were found rather than describing them.

The population is read from the shipped files, so a finding added to `findings.toml` reaches these
tests without an edit here.
"""
from __future__ import annotations

import copy
import importlib.util
import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
SCRIPT = REPO / "tools" / "check_conformance.py"

spec = importlib.util.spec_from_file_location("check_conformance", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class TheRegisterAnswersToTheNote(unittest.TestCase):
    def setUp(self) -> None:
        self.data = mod.load()
        self.note = mod.NOTE.read_text(encoding="utf-8")

    def test_the_shipped_register_and_note_agree(self):
        mod.grade(self.data)
        mod.grade_note(self.data, self.note)

    def test_a_finding_with_no_row_is_refused(self):
        stripped = "\n".join(l for l in self.note.splitlines() if not mod.ROW.match(l))
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade_note(self.data, stripped)
        self.assertEqual(caught.exception.code, "FINDING-NOT-STATED")

    def test_a_row_with_no_finding_is_refused(self):
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade_note(self.data,
                           self.note + "\n| C-99 | invented clause | invented question | nothing |\n")
        self.assertEqual(caught.exception.code, "ROW-NOT-REGISTERED")

    def test_a_row_the_parser_cannot_read_is_refused_rather_than_skipped(self):
        # Made necessary by the column arms: they need every cell, and a stricter pattern silently ignores
        # a short row. Ignoring is the wrong failure -- the row would simply disappear from the join.
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade_note(self.data, self.note + "\n| C-99 | invented | nothing |\n")
        self.assertEqual(caught.exception.code, "NOTE-ROW-MALFORMED")

    def test_published_columns_are_the_graded_ones_not_a_paraphrase(self):
        # The paraphrase this replaced had dropped `pacs.008`, `pacs.009`, `camt.029` and `footnote 5` from
        # the locators -- the identifiers that tell a reader which block of which table to open.
        for finding in self.data["finding"]:
            row = next(l for l in self.note.splitlines()
                       if l.startswith(f"| {finding['id']} |"))
            cells = [c.strip() for c in row.split("|")]
            self.assertEqual(cells[2], finding["clause"], finding["id"])
            self.assertEqual(cells[3], finding["question"], finding["id"])

    def test_a_note_that_states_a_source_without_its_hash_is_refused(self):
        stripped = self.note.replace(self.data["source"][0]["sha256"], "0" * 64)
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade_note(self.data, stripped)
        self.assertEqual(caught.exception.code, "NOTE-DOES-NOT-PIN-THE-HASH")

    def test_a_note_that_stops_saying_what_a_withdrawal_means_is_refused(self):
        # The sentence a reader most needs when a source is gone is also the easiest to edit away, because
        # removing it breaks no other check. It used to be a whole section; the requirement was always the
        # sentence, and the section was a third of the document talking about the document.
        self.assertIn("not a refutation", self.note)
        hollowed = self.note.replace("not a refutation", "a fact")
        self.assertNotEqual(hollowed, self.note, "the doctoring must remove something")
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade_note(self.data, hollowed)
        self.assertEqual(caught.exception.code, "NOTE-DOES-NOT-SAY-WHAT-A-WITHDRAWAL-MEANS")


class EveryArmCanActuallyFire(unittest.TestCase):
    """The two arms this file's first cut could not reach, asserted so they cannot go dormant again."""

    def setUp(self) -> None:
        self.data = mod.load()

    def test_the_control_set_passes(self):
        self.assertEqual(mod.control(self.data), 0)

    def test_a_finding_that_prints_a_figure_must_name_its_population(self):
        broken = copy.deepcopy(self.data)
        broken["finding"][1].update(population="")
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade(broken)
        self.assertEqual(caught.exception.code, "FIGURE-WITHOUT-POPULATION")

    def test_a_finding_that_observes_nothing_is_refused(self):
        # Unconditional now: there is no grade to exempt it, because every finding here is read at source.
        broken = copy.deepcopy(self.data)
        broken["finding"][0].update(observed="")
        with self.assertRaises(mod.Refusal) as caught:
            mod.grade(broken)
        self.assertEqual(caught.exception.code, "FINDING-WITHOUT-OBSERVATION")

    def test_every_source_pins_bytes_rather_than_a_title(self):
        for source in self.data["source"]:
            with self.subTest(source=source["id"]):
                self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
                self.assertIn(source["sha256"], mod.NOTE.read_text(encoding="utf-8"))


class TheRegisterRefusesToReadAsComplete(unittest.TestCase):
    def test_every_finding_states_what_would_refute_it(self):
        for finding in mod.load()["finding"]:
            with self.subTest(finding=finding["id"]):
                self.assertTrue(finding["refuted_by"].strip())

    def test_the_register_states_what_it_does_not_establish(self):
        limits = mod.load()["limit"]
        self.assertGreaterEqual(len(limits), 3)
        note = mod.NOTE.read_text(encoding="utf-8")
        for limit in limits:
            self.assertIn(limit["id"], note)


if __name__ == "__main__":
    unittest.main()

"""The release build must refuse the defects it was built to notice, not just pass on a good tree.

Three of the arms in `tools/build_release.py` exist because the artefact shipped with the defect they
describe, and each of them graded a statement rather than a fact until it was made executable:

  * a companion document printed a `reading.md` digest by hand, next to an instruction to compare
    `sha256sum -c` output against it, and the literal went stale -- so a host following the instructions
    exactly would see OK and then disagree, and rightly stop;
  * `SHA256SUMS` was graded for reading.md's line only, so a stale companion digest sat in the file a
    host runs `sha256sum -c` against;
  * the document carried no revision, and the revision it did carry in its citation was not the one the
    tarball was named for, so "version 1.0" named two different documents.

Each test below works on a temporary directory, because these arms read `dist/` and a test that mutates
the real one would be proving something about a tree nobody is publishing.
"""
from __future__ import annotations

import hashlib
import importlib.util
import pathlib
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
SCRIPT = REPO / "tools" / "build_release.py"

spec = importlib.util.spec_from_file_location("build_release", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class DistIsVerifiableByAStranger(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dist = pathlib.Path(self.tmp.name)
        for name in mod.MEMBERS:
            (self.dist / name).write_text(f"contents of {name}\n", encoding="utf-8")
        self.rewrite_sums()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def rewrite_sums(self) -> None:
        lines = [f"{hashlib.sha256((self.dist / n).read_bytes()).hexdigest()}  {n}"
                 for n in mod.MEMBERS]
        (self.dist / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_a_consistent_directory_passes(self):
        self.assertIsNone(mod.audit_sums(self.dist))

    def test_a_companion_edited_after_the_sums_were_written_is_refused(self):
        (self.dist / "COVER-NOTE.md").write_text("edited by hand\n", encoding="utf-8")
        self.assertIn("stale", mod.audit_sums(self.dist) or "")

    def test_a_member_with_no_line_in_the_sums_is_refused(self):
        (self.dist / "SHA256SUMS").write_text("\n".join(
            line for line in (self.dist / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            if "HOST-HANDOFF" not in line) + "\n", encoding="utf-8")
        self.assertIn("HOST-HANDOFF.md", mod.audit_sums(self.dist) or "")

    def test_a_sums_line_naming_nothing_is_refused(self):
        with (self.dist / "SHA256SUMS").open("a", encoding="utf-8") as sums:
            sums.write(f"{'a' * 64}  ghost.md\n")
        self.assertIn("ghost.md", mod.audit_sums(self.dist) or "")

    def test_a_hand_written_digest_in_a_companion_is_refused(self):
        self.rewrite_sums()
        allowed = mod.allowed_companion_hashes(self.dist)
        self.assertIsNone(mod.audit_companions(self.dist, allowed))
        with (self.dist / "HOST-HANDOFF.md").open("a", encoding="utf-8") as handoff:
            handoff.write(f"\nreading.md  {'c' * 64}\n")
        self.assertIn("HOST-HANDOFF.md", mod.audit_companions(
            self.dist, mod.allowed_companion_hashes(self.dist)) or "")

    def test_the_source_hash_is_allowed_in_a_companion(self):
        # COVER-NOTE and HOST-HANDOFF both tell a reader to fetch the source and check its hash, so the
        # source's own sha256 has to be permitted; only digests this build cannot vouch for are refused.
        source_hash = mod.tomllib.loads(mod.DATA.read_text(encoding="utf-8"))["source"][0]["sha256"]
        with (self.dist / "COVER-NOTE.md").open("a", encoding="utf-8") as cover:
            cover.write(f"\nconfirm the source is {source_hash}\n")
        self.assertIsNone(mod.audit_companions(
            self.dist, mod.allowed_companion_hashes(self.dist)))


class TheDocumentCarriesNoRevisionLabel(unittest.TestCase):
    """A version number is a second name for a document whose first name is its hash.

    It has already disagreed with the hash once -- two different documents were published as "1.0" -- and a
    revision label sits beside a date at the top of a file that travels outside the repository. The hash is
    not merely a better identifier; it is the only one that cannot be wrong.
    """

    def test_the_build_defines_no_version(self):
        self.assertFalse(hasattr(mod, "VERSION"),
                         "a version constant is a second name for the document, and second names drift")

    def test_the_generated_header_names_the_document_by_hash_not_by_revision(self):
        built = mod.build()
        head = built[:600]
        self.assertIn("no version and no date", head)
        self.assertIn("sha256", head)
        self.assertNotRegex(head, r"(?i)revision\s+\d")

    def test_the_note_does_not_offer_a_version_or_a_date_to_cite(self):
        note = mod.NOTE.read_text(encoding="utf-8")
        self.assertNotRegex(note, r"(?i)\*\*version\*\*")
        self.assertNotRegex(note, r"version\s+\d+\.\d+")


if __name__ == "__main__":
    unittest.main()

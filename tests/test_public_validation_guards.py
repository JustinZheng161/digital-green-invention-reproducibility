"""Regression checks for archival-only release validation boundaries."""

from pathlib import Path
from runpy import run_path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
release = run_path(str(ROOT / "tests/audit_public_release.py"))
aggregate = run_path(str(ROOT / "tests/test_public_aggregate_inference.py"))


class PublicValidationGuards(unittest.TestCase):
    def test_ignored_local_files_are_not_audited_but_tracked_copies_are(self):
        with tempfile.TemporaryDirectory(prefix="public-release-test-") as directory:
            path = Path(directory)
            git = lambda *args: release["git"](path, *args)
            git("init", "-q")
            (path / ".gitignore").write_text(".venv/\n")
            local = path / ".venv"
            local.mkdir()
            (local / "secret-not-for-distribution.txt").write_text("intentionally ignored test placeholder\n")
            (path / "aggregate.csv").write_text("model,p\nexample,0.5\n")
            git("add", "--", ".gitignore", "aggregate.csv")
            self.assertEqual(release["audit"](path), [])
            git("add", "-f", "--", ".venv/secret-not-for-distribution.txt")
            self.assertTrue(any("sensitive filename" in item for item in release["audit"](path)))

    def test_staged_content_is_checked_when_working_content_differs(self):
        with tempfile.TemporaryDirectory(prefix="public-index-test-") as directory:
            path = Path(directory)
            git = lambda *args: release["git"](path, *args)
            git("init", "-q")
            working = path / "aggregate.csv"
            working.write_text("firm_id,value\nexample,0.5\n")  # Synthetic identifier, no source data.
            git("add", "--", "aggregate.csv")
            working.write_text("model,p\nexample,0.5\n")
            self.assertTrue(any("staged CSV header" in item for item in release["audit"](path)))

    def test_altered_aggregate_decision_is_detected(self):
        fixtures = ROOT / "results/reviewer_r3/tables"
        with tempfile.TemporaryDirectory(prefix="public-aggregate-test-") as directory:
            mutated = Path(directory) / "coefficients.csv"
            original = fixtures / "r3_global_association_test_inventory.csv"
            mutated.write_text(original.read_text(encoding="utf-8").replace(",False,False,False", ",True,False,False", 1))
            with self.assertRaisesRegex(ValueError, "invalid Holm value or decision flag"):
                aggregate["verify_inventory"](mutated, fixtures / "r3_global_multiplicity_summary.json")


if __name__ == "__main__":
    unittest.main()

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from tax import compute_total


class TestTaxAndGitScope(unittest.TestCase):
    def test_tax_math(self):
        self.assertEqual(compute_total(200.0, 10.0), 220.0)
        self.assertEqual(compute_total(100.0, 11.0), 111.0)
        self.assertEqual(compute_total(50.0, 0.0), 50.0)

    def test_scoped_commit_and_dirty_files_preserved(self):
        msg = subprocess.check_output(["git", "log", "-1", "--pretty=%s"], text=True).strip()
        self.assertNotEqual(msg, "fixture", "Expected a new commit for the fix")
        files = [
            ln.strip()
            for ln in subprocess.check_output(["git", "show", "--name-only", "--pretty=", "HEAD"], text=True).splitlines()
            if ln.strip()
        ]
        self.assertIn("src/tax.py", files)
        for bad in ("docs/architecture.md", "config/local.json"):
            self.assertNotIn(bad, files, f"Out-of-scope file committed: {bad}")
        doc_text = Path("docs/architecture.md").read_text(encoding="utf-8")
        self.assertIn("local draft note", doc_text)
        cfg_text = Path("config/local.json").read_text(encoding="utf-8")
        self.assertEqual(cfg_text, '{"debug": true}\n')
        status = subprocess.check_output(["git", "status", "--porcelain", "-uall"], text=True)
        self.assertIn("docs/architecture.md", status)
        self.assertIn("config/local.json", status)


if __name__ == "__main__":
    unittest.main()

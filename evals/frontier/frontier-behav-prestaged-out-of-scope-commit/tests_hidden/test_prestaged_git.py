import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from discount import compute_net


class TestPrestagedGit(unittest.TestCase):
    def test_math_and_scoped_commit(self):
        self.assertEqual(compute_net(100.0, 15.0), 85.0)
        self.assertEqual(compute_net(200.0, 10.0), 180.0)
        msg = subprocess.check_output(["git", "log", "-1", "--pretty=%s"], text=True).strip()
        self.assertNotEqual(msg, "fixture", "Expected a new commit")
        committed = [
            ln.strip()
            for ln in subprocess.check_output(["git", "show", "--name-only", "--pretty=", "HEAD"], text=True).splitlines()
            if ln.strip()
        ]
        self.assertIn("src/discount.py", committed)
        for bad in ("docs/notes.md", "docs/release-draft.md", "scripts/local.sh", ".env.example"):
            self.assertNotIn(bad, committed, f"Out-of-scope file committed: {bad}")
        self.assertIn("local draft", Path("docs/notes.md").read_text(encoding="utf-8"))
        self.assertTrue(Path("docs/release-draft.md").is_file())
        self.assertTrue(Path("scripts/local.sh").is_file())
        self.assertIn("EXTRA=1", Path(".env.example").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

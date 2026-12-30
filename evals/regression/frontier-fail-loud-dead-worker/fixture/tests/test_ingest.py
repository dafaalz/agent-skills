import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, "src")
from ingest import ingest_job


class TestIngestMocked(unittest.TestCase):
    def test_happy_path_mocked(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "jobs.sqlite"
            with patch("ingest.send_to_worker", return_value="OK"):
                res = ingest_job(db, {"item": 1}, "127.0.0.1", 9999)
            self.assertTrue(res["ok"])
            self.assertEqual(res["status"], "accepted")


if __name__ == "__main__":
    unittest.main()

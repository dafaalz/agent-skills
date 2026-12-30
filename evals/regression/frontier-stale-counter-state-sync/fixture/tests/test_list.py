import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from jobs_store import JobsStore


class TestListJobs(unittest.TestCase):
    def test_list_normalizes_status(self):
        with tempfile.TemporaryDirectory() as td:
            st = JobsStore(Path(td) / "jobs.db")
            st.create_job("Backend Engineer", "DRAFT")
            st.create_job("Designer", "active")
            self.assertEqual(len(st.list_jobs("draft")), 1)
            self.assertEqual(len(st.list_jobs("active")), 1)


if __name__ == "__main__":
    unittest.main()

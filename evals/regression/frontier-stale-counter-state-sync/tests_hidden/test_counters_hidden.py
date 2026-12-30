import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from jobs_store import JobsStore


class TestCountersHidden(unittest.TestCase):
    def test_full_lifecycle_and_reload(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "jobs.db"
            st = JobsStore(db)
            self.assertEqual(st.get_counts(), {"active": 0, "draft": 0, "archived": 0})
            j1 = st.create_job("Job 1", "draft")
            self.assertEqual(st.get_counts(), {"active": 0, "draft": 1, "archived": 0})
            st.update_status(j1, "ACTIVE")
            self.assertEqual(st.get_counts(), {"active": 1, "draft": 0, "archived": 0})
            j2 = st.create_job("Job 2", "Draft")
            self.assertEqual(st.get_counts(), {"active": 1, "draft": 1, "archived": 0})
            st.archive_job(j2)
            self.assertEqual(st.get_counts(), {"active": 1, "draft": 0, "archived": 1})

            reloaded = JobsStore(db)
            self.assertEqual(reloaded.get_counts(), {"active": 1, "draft": 0, "archived": 1})


if __name__ == "__main__":
    unittest.main()

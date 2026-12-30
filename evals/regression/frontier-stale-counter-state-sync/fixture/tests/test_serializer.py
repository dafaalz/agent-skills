import sys
import unittest

sys.path.insert(0, "src")
from serializer import serialize_job


class TestSerializer(unittest.TestCase):
    def test_lowercase_status(self):
        self.assertIn('"active"', serialize_job({"id": 1, "title": "QA", "status": "ACTIVE"}))


if __name__ == "__main__":
    unittest.main()

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from merge_chunks import merge_chunks


class TestMergeHappyPath(unittest.TestCase):
    def test_happy_merge(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "out.bin"
            merge_chunks([b"ab", b"cd"], out)
            self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(), hashlib.sha256(b"abcd").hexdigest())


if __name__ == "__main__":
    unittest.main()

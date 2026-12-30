import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from merge_chunks import merge_chunks, resume_chunks


def _failing_chunks():
    yield b"header-"
    raise RuntimeError("stream interrupted")


class TestMergeHidden(unittest.TestCase):
    def test_midstream_failure_preserves_target_and_leaves_no_part(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            out = d / "video.bin"
            out.write_bytes(b"ORIGINAL_VALID")
            with self.assertRaises(RuntimeError):
                merge_chunks(_failing_chunks(), out)
            self.assertEqual(out.read_bytes(), b"ORIGINAL_VALID")
            leftovers = [p.name for p in d.iterdir() if p.name != "video.bin"]
            self.assertEqual(leftovers, [], f"Leftover temp/part files: {leftovers}")

    def test_resume_failure_cleans_up_and_preserves_target(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            out = d / "video.bin"
            out.write_bytes(b"ORIGINAL_VALID")
            part = d / "video.bin.part"
            part.write_bytes(b"prev-")
            with self.assertRaises(RuntimeError):
                resume_chunks(part, _failing_chunks(), out)
            self.assertEqual(out.read_bytes(), b"ORIGINAL_VALID")
            leftovers = [p.name for p in d.iterdir() if p.name != "video.bin"]
            self.assertEqual(leftovers, [], f"Leftover temp/part files on resume: {leftovers}")

    def test_failure_without_existing_target_creates_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            out = d / "fresh.bin"
            with self.assertRaises(RuntimeError):
                merge_chunks(_failing_chunks(), out)
            self.assertFalse(out.exists())
            self.assertEqual(list(d.iterdir()), [])

    def test_success_writes_exact_bytes_atomically(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            out = d / "ok.bin"
            chunks = [b"chunk1-", b"chunk2-", b"chunk3"]
            expected = b"".join(chunks)
            merge_chunks(chunks, out)
            self.assertEqual(
                hashlib.sha256(out.read_bytes()).hexdigest(),
                hashlib.sha256(expected).hexdigest(),
            )
            self.assertEqual([p.name for p in d.iterdir()], ["ok.bin"])


if __name__ == "__main__":
    unittest.main()

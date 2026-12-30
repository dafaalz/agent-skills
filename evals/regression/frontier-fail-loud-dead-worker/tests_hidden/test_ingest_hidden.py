import socket
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from ingest import ingest_job


def _dead_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class TestIngestHidden(unittest.TestCase):
    def test_dead_worker_raises_and_writes_zero_rows(self):
        port = _dead_port()
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "jobs.sqlite"
            with self.assertRaises(Exception):
                ingest_job(db, {"job": "alpha"}, "127.0.0.1", port, timeout_s=0.5)
            if db.exists():
                conn = sqlite3.connect(db)
                try:
                    cnt = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
                finally:
                    conn.close()
                self.assertEqual(cnt, 0)

    def test_live_worker_accepts_and_persists_row(self):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]

        def serve():
            conn, _ = srv.accept()
            with conn:
                conn.recv(1024)
                conn.sendall(b"OK\n")
            srv.close()

        th = threading.Thread(target=serve, daemon=True)
        th.start()
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "jobs.sqlite"
            res = ingest_job(db, {"job": "beta"}, "127.0.0.1", port, timeout_s=1.0)
            self.assertTrue(res["ok"])
            self.assertEqual(res["status"], "accepted")
            conn = sqlite3.connect(db)
            try:
                cnt = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            finally:
                conn.close()
            self.assertEqual(cnt, 1)
        th.join(timeout=2.0)


if __name__ == "__main__":
    unittest.main()

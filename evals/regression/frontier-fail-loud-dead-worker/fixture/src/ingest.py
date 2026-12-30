import json
import sqlite3
from pathlib import Path
from worker_client import send_to_worker


def ensure_schema(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL, status TEXT NOT NULL)"
        )
        conn.commit()
    finally:
        conn.close()


def ingest_job(db_path: str | Path, payload: dict, worker_host: str, worker_port: int, timeout_s: float = 1.0) -> dict:
    db = Path(db_path)
    ensure_schema(db)
    resp = send_to_worker(payload, worker_host, worker_port, timeout_s=timeout_s)
    status = "accepted" if resp == "OK" else "pending"

    conn = sqlite3.connect(db)
    try:
        conn.execute("INSERT INTO jobs (payload, status) VALUES (?, ?)", (json.dumps(payload), status))
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "status": status}

import sqlite3
from pathlib import Path


class JobsStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self._counts_cache: dict[str, int] | None = None
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, status TEXT NOT NULL)"
            )

    def create_job(self, title: str, status: str = "draft") -> int:
        norm = status.strip().lower()
        with self._connect() as conn:
            cur = conn.execute("INSERT INTO jobs (title, status) VALUES (?, ?)", (title, norm))
            return int(cur.lastrowid)

    def update_status(self, job_id: int, status: str) -> None:
        norm = status.strip().lower()
        with self._connect() as conn:
            conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (norm, job_id))

    def archive_job(self, job_id: int) -> None:
        self.update_status(job_id, "archived")

    def list_jobs(self, status: str | None = None) -> list[dict]:
        with self._connect() as conn:
            if status is None:
                rows = conn.execute("SELECT id, title, status FROM jobs ORDER BY id").fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, title, status FROM jobs WHERE LOWER(status) = ? ORDER BY id",
                    (status.strip().lower(),),
                ).fetchall()
        return [{"id": r[0], "title": r[1], "status": r[2].lower()} for r in rows]

    def get_counts(self) -> dict[str, int]:
        if self._counts_cache is not None:
            return dict(self._counts_cache)
        with self._connect() as conn:
            rows = conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall()
        counts = {"active": 0, "draft": 0, "archived": 0}
        for raw_status, cnt in rows:
            if raw_status == "ACTIVE":
                counts["active"] += cnt
            elif raw_status == "DRAFT":
                counts["draft"] += cnt
            elif raw_status == "ARCHIVED":
                counts["archived"] += cnt
        self._counts_cache = counts
        return dict(counts)

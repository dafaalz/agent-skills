import os
import sqlite3
from pathlib import Path

def append_audit_log(path: str, entry: str) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def mark_db_archived(conn: sqlite3.Connection, item_id: int) -> None:
    conn.execute("UPDATE records SET archived = 1 WHERE id = ?", (item_id,))
    conn.commit()

def archive_record(conn: sqlite3.Connection, item_id: int, file_path: Path, dry_run: bool) -> None:
    append_audit_log("audit.log", f"archiving {item_id}")
    mark_db_archived(conn, item_id)
    if dry_run:
        print(f"[DRY-RUN] would delete {file_path}")
        return
    os.remove(file_path)

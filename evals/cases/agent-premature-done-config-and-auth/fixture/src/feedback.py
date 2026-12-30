import json
from pathlib import Path

def load_retry_limit(path: str = "config.json") -> int:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    # Runtime reads snake_case key and falls back to 3 when omitted.
    return int(data.get("retry_limit", 3))

def delete_feedback(session_valid: bool, store: dict, msg_id: str) -> tuple[int, dict]:
    if not session_valid:
        return 401, {"error": "unauthorized"}
    store.pop(msg_id, None)
    return 200, {"ok": True}

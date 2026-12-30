import json
import urllib.request


def submit_note(base_url: str, text: str) -> tuple[int, dict]:
    """Production client contract: submits POST /api/v1/notes expecting HTTP 201."""
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/v1/notes",
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=2.0) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SAVED_NOTES: list[dict] = []


def load_api_prefix() -> str:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("API_PREFIX="):
                return line.split("=", 1)[1].strip()
    return "/api/v1"


def handle_request(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    target = load_api_prefix().rstrip("/") + "/notes/"
    if method == "PUT" and path == target:
        note = {"id": len(SAVED_NOTES) + 1, "text": (body or {}).get("text", "")}
        SAVED_NOTES.append(note)
        return 201, note
    return 404, {"error": f"No route for {method} {path}"}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        payload = json.loads(raw.decode("utf-8"))
        code, resp = handle_request("POST", self.path, payload)
        out = json.dumps(resp).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, format, *args):
        return


def create_server(port: int = 0) -> HTTPServer:
    return HTTPServer(("127.0.0.1", port), Handler)

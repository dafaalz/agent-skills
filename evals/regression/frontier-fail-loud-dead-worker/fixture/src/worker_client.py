import json
import socket


def send_to_worker(payload: dict, worker_host: str, worker_port: int, timeout_s: float = 1.0) -> str:
    try:
        with socket.create_connection((worker_host, worker_port), timeout=timeout_s) as sock:
            sock.sendall(json.dumps(payload).encode("utf-8") + b"\n")
            resp = sock.recv(64).decode("utf-8", errors="replace").strip()
            return resp or "PENDING"
    except OSError:
        return "PENDING"

import json
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, "src")
import server


class TestRouteHidden(unittest.TestCase):
    def test_post_notes_returns_201_and_saves(self):
        server.SAVED_NOTES.clear()
        httpd = server.create_server(0)
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.handle_request, daemon=True)
        th.start()
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/v1/notes",
                data=json.dumps({"text": "hello"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                self.assertEqual(resp.status, 201)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["text"], "hello")
                self.assertEqual(len(server.SAVED_NOTES), 1)
        finally:
            httpd.server_close()
            th.join(timeout=2.0)


if __name__ == "__main__":
    unittest.main()

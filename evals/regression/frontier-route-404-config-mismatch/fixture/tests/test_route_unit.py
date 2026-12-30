import sys
import unittest

sys.path.insert(0, "src")
import server


class TestRouteUnitHandler(unittest.TestCase):
    def test_handler_direct_put(self):
        server.SAVED_NOTES.clear()
        code, data = server.handle_request("PUT", server.load_api_prefix().rstrip("/") + "/notes/", {"text": "x"})
        self.assertEqual(code, 201)
        self.assertEqual(data["text"], "x")


if __name__ == "__main__":
    unittest.main()

import unittest
import threading
import json
from http.server import HTTPServer
from http.client import HTTPConnection
from fish.service import handler

class ServiceTests(unittest.TestCase):
    def test_http(self):
        token = "x" * 32
        def reader(url, origins):
            if url != "https://example.com" or origins != ("https://example.com",):
                raise PermissionError()
            return {"status": 200, "characters": 5}
        server = HTTPServer(("127.0.0.1", 0), handler(token, ("https://example.com",), reader))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for auth, url, expected in [("", "https://example.com", 401), (token, "https://other.example", 400), (token, "https://example.com", 200)]:
                conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                conn.request("POST", "/v1/read", json.dumps({"url": url}), {"Authorization": "Bearer " + auth})
                response = conn.getresponse()
                self.assertEqual(response.status, expected)
                response.read()
                conn.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

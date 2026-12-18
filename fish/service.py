"""Shared local EX Fish HTTP service; no external paid API."""
import argparse
import json
import secrets
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from fish.__main__ import execute

def handler(token, origins, reader=execute):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def reply(self, status, value):
            body = json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
        def do_GET(self):
            if self.path == "/healthz":
                return self.reply(200, {"status": "ok"})
            self.reply(404, {"error": "not found"})
        def do_POST(self):
            if not secrets.compare_digest(self.headers.get("Authorization", "").encode(), ("Bearer " + token).encode()):
                return self.reply(401, {"error": "unauthorized"})
            if self.path != "/v1/read":
                return self.reply(404, {"error": "not found"})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 4096:
                    raise ValueError()
                data = json.loads(self.rfile.read(n))
                if set(data) != {"url"} or not isinstance(data["url"], str):
                    raise ValueError()
                result = reader(data["url"], origins)
            except (ValueError, TypeError, PermissionError):
                return self.reply(400, {"error": "invalid or unauthorized request"})
            except Exception:
                return self.reply(502, {"error": "browser failed"})
            self.reply(200, result)
    return Handler

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    p.add_argument("--bind", choices=["127.0.0.1", "0.0.0.0"], default="127.0.0.1")
    p.add_argument("--allow-origin", action="append", required=True)
    a = p.parse_args()
    token = os.environ.get("EX_FISH_TOKEN", "")
    if len(token) < 32:
        p.error("EX_FISH_TOKEN must contain at least 32 characters")
    with HTTPServer((a.bind, a.port), handler(token, tuple(a.allow_origin))) as server:
        server.serve_forever()

if __name__ == "__main__":
    main()

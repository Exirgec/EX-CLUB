"""Loopback-only dashboard for the shared SQLite mission queue."""
import argparse
import json
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .board import Board

def make_server(db, evidence, port=8765):
    token=secrets.token_urlsafe(32)
    root=Path(__file__).parent
    # Initialize before requests start.
    Board(db,evidence).close()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass  # Never log task content or request tokens.
        def send(self,status,body,mime="application/json"):
            if isinstance(body,dict):
                body=json.dumps(body,ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type",mime+"; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
            self.send_header("Referrer-Policy","no-referrer")
            self.end_headers()
            self.wfile.write(body)
        def host_ok(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        def do_GET(self):
            if not self.host_ok():
                return self.send(403,{"error":"Local access only"})
            if self.path=="/":
                html=(root/"dashboard.html").read_text().replace("__SESSION_TOKEN__",token)
                return self.send(200,html.encode(),"text/html")
            if self.path in ("/dashboard.js","/dashboard.css"):
                file=root/self.path[1:]
                return self.send(200,file.read_bytes(),"application/javascript" if file.suffix==".js" else "text/css")
            if self.path=="/api/state":
                if not secrets.compare_digest(self.headers.get("X-M2M-Token",""),token):
                    return self.send(403,{"error":"Invalid local session"})
                b=Board(db,evidence)
                try: return self.send(200,b.snapshot())
                finally: b.close()
            return self.send(404,{"error":"Not found"})
        def do_POST(self):
            origin=f"http://127.0.0.1:{self.server.server_port}"
            if (not self.host_ok() or self.headers.get("Origin")!=origin
                or not secrets.compare_digest(self.headers.get("X-M2M-Token",""),token)):
                return self.send(403,{"error":"Invalid local session"})
            if self.path not in ("/api/create","/api/action"):
                return self.send(404,{"error":"Not found"})
            if self.headers.get_content_type()!="application/json":
                return self.send(415,{"error":"JSON required"})
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=16384: raise ValueError("Invalid request size")
                payload=json.loads(self.rfile.read(size))
                if not isinstance(payload,dict): raise ValueError("Object required")
                b=Board(db,evidence)
                try:
                    if self.path=="/api/create":
                        res=b.create(**payload)
                    else:
                        res=b.action(**payload)
                    return self.send(200,res)
                finally: b.close()
            except (ValueError,TypeError,FileNotFoundError) as e:
                return self.send(400,{"error":str(e)})
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    return server

def main():
    p=argparse.ArgumentParser(description="Start EX M2M on the local computer only")
    p.add_argument("--db",required=True)
    p.add_argument("--evidence",required=True)
    p.add_argument("--port",type=int,default=8765)
    a=p.parse_args()
    os.umask(0o077)
    server=make_server(str(Path(a.db).resolve()),str(Path(a.evidence).resolve()),a.port)
    stop=threading.Event()
    def watch():
        while not stop.wait(15):
            b=Board(a.db,a.evidence)
            try: b.tick()
            finally: b.close()
    worker=threading.Thread(target=watch,daemon=True)
    worker.start()
    print(f"EX M2M local: http://127.0.0.1:{server.server_port}",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        stop.set()
        worker.join()
        server.server_close()
if __name__=="__main__":
    main()

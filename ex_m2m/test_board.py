import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
import re
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .board import Board
from .queue import Queue
from .web import make_server

class BoardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.ev=self.root/"evidence";self.ev.mkdir()
        self.db=self.root/"private.db"
        self.time=datetime(2026,12,19,12,tzinfo=timezone.utc)
        self.b=Board(self.db,self.ev,lambda:self.time)
    def tearDown(self):
        self.b.close();self.temp.cleanup()
    def create(self,job="a",**kw):
        return self.b.create(project="EXIR",job=job,title="Synthetic task "+job,owner="EX Pilot",**kw)
    def test_duplicate_and_conflict(self):
        self.assertEqual(self.create(),self.create())
        with self.assertRaises(ValueError):
            self.b.create(project="EXIR",job="a",title="different",owner="EX Pilot")
        self.assertEqual(len(self.b.snapshot()["missions"]),1)
    def test_dependency_and_artifact(self):
        a=self.create(); b=self.create("b",dependency=a["id"])
        with self.assertRaises(ValueError): self.b.action(b["id"],"start")
        self.b.action(a["id"],"start")
        with self.assertRaises(FileNotFoundError): self.b.action(a["id"],"submit_evidence",evidence="missing")
        (self.ev/"result.txt").write_text("Synthetic inventory result")
        self.b.action(a["id"],"submit_evidence",evidence="result.txt")
        self.assertEqual(self.b.row(a["id"])["status"],"review")
        self.b.action(a["id"],"verify_local")
        self.assertEqual(self.b.action(b["id"],"start")["status"],"running")
    def test_timeout_owner_and_resume(self):
        a=self.create();self.b.action(a["id"],"start")
        self.time+=timedelta(minutes=59)
        self.assertEqual(self.b.tick(),0)
        self.time+=timedelta(minutes=1)
        self.assertEqual(self.b.tick(),1)
        self.assertEqual(self.b.tick(),0)
        r=self.b.row(a["id"])
        self.assertEqual((r["status"],r["owner"],r["reason"]),("blocked","EX Pilot","timeout"))
        self.assertTrue(r["next_skill"])
        self.assertEqual(self.b.action(a["id"],"resume")["status"],"running")
    def test_heartbeat_and_due(self):
        a=self.create(due=(self.time+timedelta(minutes=20)).isoformat())
        self.b.action(a["id"],"start")
        self.time+=timedelta(minutes=40);self.b.action(a["id"],"heartbeat")
        self.time+=timedelta(minutes=40)
        r=self.b.snapshot()["missions"][0]
        self.assertEqual(r["status"],"running");self.assertTrue(r["overdue"])
    def test_evidence_tamper_and_escape(self):
        a=self.create();self.b.action(a["id"],"start")
        (self.root/"outside.txt").write_text("private")
        with self.assertRaises(ValueError):
            self.b.action(a["id"],"submit_evidence",evidence="../outside.txt")
        f=self.ev/"work.txt";f.write_text("before")
        self.b.action(a["id"],"submit_evidence",evidence="work.txt")
        f.write_text("after")
        with self.assertRaises(ValueError):self.b.action(a["id"],"verify_local")
        self.assertEqual(self.b.row(a["id"])["status"],"review")
    def test_legacy_and_persistence(self):
        old=Queue(self.db); old.register("import");old.submit("import-1","import","snapshot")
        old.claim("import-1","import");old.finish("import-1","import",{"scope":"import"})
        a=self.create()
        with self.assertRaises(ValueError):old.claim(a["id"],"EX Pilot")
        self.b.action(a["id"],"start")
        with self.assertRaises(ValueError):old.finish(a["id"],"EX Pilot",{})
        old.db.close()
        self.b.close();self.b=Board(self.db,self.ev,lambda:self.time)
        self.assertEqual(len(self.b.snapshot()["missions"]),1)
        self.assertEqual(self.b.row(a["id"])["status"],"running")
    def test_atomic_duplicate_across_connections(self):
        barrier=threading.Barrier(2);results=[]
        def run():
            b=Board(self.db,self.ev,lambda:self.time)
            try:
                barrier.wait()
                results.append(b.create(project="EXIR",job="same",title="one",owner="EX Pilot")["id"])
            finally:b.close()
        a=threading.Thread(target=run);b=threading.Thread(target=run);a.start();b.start();a.join();b.join()
        self.assertEqual(results,["EXIR:same"]*2)
        self.assertEqual(len(self.b.snapshot()["missions"]),1)
    def test_http(self):
        server=make_server(self.db,self.ev,0)
        thread=threading.Thread(target=server.serve_forever);thread.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            html=urllib.request.urlopen(base).read().decode()
            self.assertIn("EX M2M",html)
            token=re.search('name="m2m-token" content="([^"]+)"',html)[1]
            with self.assertRaises(urllib.error.HTTPError) as rejected:urllib.request.urlopen(base+"/api/state")
            self.assertEqual(rejected.exception.code,403)
            def post(path,obj,origin=base):
                return json.loads(urllib.request.urlopen(urllib.request.Request(base+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json","Origin":origin,"X-M2M-Token":token})).read())
            payload={"project":"EXIR","job":"http","title":"Synthetic HTTP mission","owner":"EX Pilot"}
            with self.assertRaises(urllib.error.HTTPError) as denied:post("/api/create",payload,"https://foreign.example")
            self.assertEqual(denied.exception.code,403)
            value=post("/api/create",payload);self.assertEqual(value["status"],"ready")
            val=post("/api/action",{"key":value["id"],"action":"start"});self.assertEqual(val["status"],"running")
            data=json.loads(urllib.request.urlopen(urllib.request.Request(base+"/api/state",headers={"X-M2M-Token":token})).read())
            self.assertEqual(data["missions"][0]["id"],value["id"])
            self.assertIn("text/css",urllib.request.urlopen(base+"/dashboard.css").headers["Content-Type"])
            self.assertIn("application/javascript",urllib.request.urlopen(base+"/dashboard.js").headers["Content-Type"])
        finally:
            server.shutdown();thread.join();server.server_close()
if __name__=="__main__":unittest.main()

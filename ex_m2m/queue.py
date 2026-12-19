"""EX M2M local mission queue. Trusted local operator only; no network API."""
import sqlite3, json, hashlib, argparse, tempfile
from contextlib import closing
from datetime import datetime, timezone
def now(): return datetime.now(timezone.utc).isoformat()
class Queue:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS missions(id TEXT PRIMARY KEY, agent TEXT REFERENCES agents(id), task TEXT NOT NULL, dependency TEXT REFERENCES missions(id), status TEXT NOT NULL DEFAULT 'ready', receipt TEXT);
        CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, mission TEXT, event TEXT, at TEXT);
        """)
    def register(self,agent):
        with self.db: self.db.execute("INSERT OR IGNORE INTO agents VALUES (?)",(agent,))
    def submit(self,id,agent,task,dependency=None):
        with self.db:
            self.db.execute("INSERT INTO missions(id,agent,task,dependency) VALUES (?,?,?,?)",(id,agent,task,dependency))
            self.log(id,'ready')
    def log(self,id,event):
        self.db.execute("INSERT INTO audit(mission,event,at) VALUES (?,?,?)",(id,event,now()))
    def _deny_managed(self,id):
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='m2m_details'").fetchone():
            if self.db.execute("SELECT 1 FROM m2m_details WHERE id=?",(id,)).fetchone():
                raise ValueError('managed mission: use the EX M2M dashboard')
    def claim(self,id,agent):
        with self.db:
            self._deny_managed(id)
            n=self.db.execute("""UPDATE missions SET status='running' WHERE id=? AND agent=? AND status='ready' AND (dependency IS NULL OR dependency IN (SELECT id FROM missions WHERE status='done'))""",(id,agent)).rowcount
            if n!=1: raise ValueError('claim denied')
            self.log(id,'running')
    def finish(self,id,agent,result):
        payload=json.dumps(result,sort_keys=True,ensure_ascii=False)
        receipt=json.dumps({'result':result,'sha256':hashlib.sha256(payload.encode()).hexdigest()})
        with self.db:
            self._deny_managed(id)
            n=self.db.execute("UPDATE missions SET status='done',receipt=? WHERE id=? AND agent=? AND status='running'",(receipt,id,agent)).rowcount
            if n!=1: raise ValueError('finish denied')
            self.log(id,'done')
        return json.loads(receipt)
    def list(self):
        return self.db.execute("SELECT id,agent,status,receipt FROM missions ORDER BY id").fetchall()
def demo():
    with tempfile.TemporaryDirectory() as d:
        q=Queue(d+'/exir.sqlite')
        for a in ('GPTi','Pani','Gogoli'): q.register(a)
        q.submit('beauty-1','Pani','Synthetic EXIR.BEAUTY service inventory')
        q.submit('beauty-2','Gogoli','Verify inventory receipt','beauty-1')
        for id,a in [('beauty-2','Gogoli'),('beauty-1','GPTi')]:
            try: q.claim(id,a)
            except ValueError: pass
            else: raise AssertionError('unauthorized or premature claim')
        q.claim('beauty-1','Pani')
        r=q.finish('beauty-1','Pani',{'services':3,'synthetic':True})
        q.claim('beauty-2','Gogoli')
        q.finish('beauty-2','Gogoli',{'verified_sha256':r['sha256']})
        assert all(x[2]=='done' for x in q.list())
        print(json.dumps(q.list(),ensure_ascii=False))
        q.db.close()
if __name__=='__main__': demo()

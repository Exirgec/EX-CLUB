"""EX Phoenix: durable local execution queue, standard library only."""
import sqlite3
import time
import json
import uuid

class Queue:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=30, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL,
            attempts INTEGER DEFAULT 0, max_attempts INTEGER NOT NULL,
            ready REAL NOT NULL, lease REAL, token TEXT, receipt TEXT)""")

    def submit(self, key, payload, approval=False, max_attempts=3):
        if max_attempts < 1:
            raise ValueError("max_attempts")
        encoded = json.dumps(payload, sort_keys=True)
        self.db.execute("INSERT OR IGNORE INTO jobs(id,payload,state,max_attempts,ready) VALUES(?,?,?,?,?)",
                        (key, encoded, "held" if approval else "pending", max_attempts, time.time()))
        if self.db.execute("SELECT payload FROM jobs WHERE id=?", (key,)).fetchone()[0] != encoded:
            raise ValueError("idempotency conflict")

    def approve(self, key):
        return self.db.execute("UPDATE jobs SET state='pending' WHERE id=? AND state='held'", (key,)).rowcount == 1

    def claim(self, lease_seconds=60):
        if lease_seconds <= 0:
            raise ValueError("lease")
        now = time.time()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            # Expired work is quarantined: external effects may already have happened.
            self.db.execute("UPDATE jobs SET state='uncertain' WHERE state='running' AND lease<=?", (now,))
            row = self.db.execute("SELECT id,payload FROM jobs WHERE state='pending' AND ready<=? ORDER BY ready,id LIMIT 1", (now,)).fetchone()
            result = None
            if row:
                token = uuid.uuid4().hex
                self.db.execute("UPDATE jobs SET state='running',attempts=attempts+1,lease=?,token=? WHERE id=?", (now+lease_seconds,token,row[0]))
                result = (row[0],json.loads(row[1]),token)
            self.db.execute("COMMIT")
            return result
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def complete(self, key, token, evidence):
        if not evidence:
            raise ValueError("evidence required")
        return self.db.execute("UPDATE jobs SET state='done',receipt=? WHERE id=? AND token=? AND state='running' AND lease>?",
                               (json.dumps(evidence),key,token,time.time())).rowcount == 1

    def fail(self, key, token, error, retry_safe=False):
        return self.db.execute("""UPDATE jobs SET state=CASE WHEN ? AND attempts<max_attempts THEN 'pending' ELSE 'failed' END,
            ready=?,receipt=?,token=NULL WHERE id=? AND token=? AND state='running' AND lease>?""",
            (int(retry_safe),time.time()+2,json.dumps({"error":str(error)}),key,token,time.time())).rowcount == 1

    def status(self,key):
        row=self.db.execute("SELECT state,attempts,receipt FROM jobs WHERE id=?", (key,)).fetchone()
        return row

    def close(self):
        self.db.close()

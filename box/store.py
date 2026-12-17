"""EX Box: local versioned records with integrity verification."""
import sqlite3
import hashlib
import json

class Box:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=20)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS records(
            name TEXT NOT NULL, version INTEGER NOT NULL, body TEXT NOT NULL,
            digest TEXT NOT NULL, PRIMARY KEY(name,version))""")
    def put(self, name, value):
        if not isinstance(name,str) or not name.strip():
            raise ValueError("Record name required")
        body = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)
        digest = hashlib.sha256(body.encode()).hexdigest()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            version = self.db.execute("SELECT COALESCE(MAX(version),0)+1 FROM records WHERE name=?",(name,)).fetchone()[0]
            self.db.execute("INSERT INTO records VALUES(?,?,?,?)",(name,version,body,digest))
        return {"name":name,"version":version,"sha256":digest}
    def get(self, name, version=None):
        if version is None:
            row = self.db.execute("SELECT version,body,digest FROM records WHERE name=? ORDER BY version DESC LIMIT 1",(name,)).fetchone()
        else:
            row = self.db.execute("SELECT version,body,digest FROM records WHERE name=? AND version=?",(name,version)).fetchone()
        if row is None:
            raise KeyError(name)
        v,body,digest = row
        if hashlib.sha256(body.encode()).hexdigest() != digest:
            raise ValueError("Integrity mismatch")
        return {"name":name,"version":v,"value":json.loads(body),"sha256":digest}
    def close(self):
        self.db.close()

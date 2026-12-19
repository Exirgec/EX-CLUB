"""Local durable receipt adapter; not a provisioned cloud binding."""
import sqlite3
import json
import hashlib

class ReceiptStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS receipts (key TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL)")
        self.db.commit()

    def put(self, key, event):
        payload = json.dumps(event, sort_keys=True, ensure_ascii=False, allow_nan=False)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO receipts VALUES (?, ?, ?)", (key, payload, digest))
            row = self.db.execute("SELECT digest FROM receipts WHERE key=?", (key,)).fetchone()
            if row[0] != digest:
                raise ValueError("Receipt key conflict")
        return {"key": key, "sha256": digest}

    def close(self):
        self.db.close()

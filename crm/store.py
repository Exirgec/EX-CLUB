"""EX CRM local prototype; use synthetic data until access controls are integrated."""
import sqlite3
class CRM:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS contacts(id TEXT PRIMARY KEY,name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS interactions(id TEXT PRIMARY KEY,contact TEXT NOT NULL REFERENCES contacts(id),note TEXT NOT NULL);
        """)
    def add_contact(self,key,name):
        if not key or not name.strip(): raise ValueError("Contact required")
        with self.db:
            self.db.execute("INSERT INTO contacts VALUES(?,?)",(key,name))
    def record(self,key,contact,note):
        if not note.strip(): raise ValueError("Note required")
        with self.db:
            self.db.execute("INSERT INTO interactions VALUES(?,?,?)",(key,contact,note))
    def history(self,contact):
        return self.db.execute("SELECT id,note FROM interactions WHERE contact=? ORDER BY rowid",(contact,)).fetchall()
    def close(self): self.db.close()

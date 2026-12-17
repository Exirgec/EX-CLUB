"""EX ERP prototype: balanced single-currency journal, integer minor units."""
import sqlite3
class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS journals(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS lines(journal TEXT REFERENCES journals(id),account TEXT NOT NULL,amount INTEGER NOT NULL);
        """)
    def post(self,key,lines):
        lines=list(lines)
        if not key or len(lines)<2 or any(not isinstance(a,str) or not a.strip() or type(n) is not int or n==0 for a,n in lines) or sum(n for a,n in lines)!=0:
            raise ValueError("Balanced journal required")
        with self.db:
            self.db.execute("INSERT INTO journals VALUES(?)",(key,))
            self.db.executemany("INSERT INTO lines VALUES(?,?,?)",[(key,a,n) for a,n in lines])
    def balances(self):
        return dict(self.db.execute("SELECT account,SUM(amount) FROM lines GROUP BY account"))
    def close(self): self.db.close()

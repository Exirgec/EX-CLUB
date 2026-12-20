"""Local supply and franchise POD records; synthetic data only."""
import sqlite3
class Supply:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=20)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS pods(id TEXT PRIMARY KEY,name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS stock(pod TEXT REFERENCES pods(id),sku TEXT,qty INTEGER NOT NULL CHECK(qty>=0),PRIMARY KEY(pod,sku));
        CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,pod TEXT REFERENCES pods(id),supplier TEXT NOT NULL,sku TEXT NOT NULL,qty INTEGER NOT NULL CHECK(qty>0),received INTEGER NOT NULL DEFAULT 0);
        """)
    def pod(self,key,name):
        if not key or not name.strip(): raise ValueError("POD required")
        with self.db: self.db.execute("INSERT INTO pods VALUES(?,?)",(key,name))
    def order(self,key,pod,supplier,sku,qty):
        if not supplier.strip() or not sku.strip() or type(qty) is not int or not 0<qty<=10**9: raise ValueError("Invalid order")
        with self.db: self.db.execute("INSERT INTO orders(id,pod,supplier,sku,qty) VALUES(?,?,?,?,?)",(key,pod,supplier,sku,qty))
    def receive(self,key):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT pod,sku,qty,received FROM orders WHERE id=?",(key,)).fetchone()
            if row is None: raise KeyError(key)
            pod,sku,qty,received=row
            if received: return False
            self.db.execute("INSERT INTO stock VALUES(?,?,?) ON CONFLICT(pod,sku) DO UPDATE SET qty=qty+excluded.qty",(pod,sku,qty))
            self.db.execute("UPDATE orders SET received=1 WHERE id=?",(key,))
            return True
    def issue(self,pod,sku,qty):
        if type(qty) is not int or qty<=0: raise ValueError("Invalid quantity")
        with self.db:
            return self.db.execute("UPDATE stock SET qty=qty-? WHERE pod=? AND sku=? AND qty>=?",(qty,pod,sku,qty)).rowcount==1
    def quantity(self,pod,sku):
        row=self.db.execute("SELECT qty FROM stock WHERE pod=? AND sku=?",(pod,sku)).fetchone()
        return row[0] if row else 0
    def close(self): self.db.close()

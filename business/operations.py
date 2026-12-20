"""Synthetic-data business prototypes; no payroll or payment processing."""
import sqlite3

class Operations:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS staff(id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY, name TEXT NOT NULL, price INTEGER NOT NULL CHECK(price>=0));
        CREATE TABLE IF NOT EXISTS sales(id TEXT PRIMARY KEY, product TEXT REFERENCES products(id), qty INTEGER NOT NULL CHECK(qty>0), total INTEGER NOT NULL);
        """)
    def hire(self,key,name,role):
        if not all(isinstance(x,str) and x.strip() for x in (key,name,role)):
            raise ValueError("Staff fields required")
        with self.db:
            self.db.execute("INSERT INTO staff VALUES(?,?,?)",(key,name,role))
    def product(self,key,name,price):
        if type(price) is not int or not 0<=price<=10**12 or not key or not name.strip():
            raise ValueError("Invalid product")
        with self.db:
            self.db.execute("INSERT INTO products VALUES(?,?,?)",(key,name,price))
    def sale(self,key,product,qty):
        if type(qty) is not int or not 1<=qty<=10**6:
            raise ValueError("Invalid quantity")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT price FROM products WHERE id=?",(product,)).fetchone()
            if row is None: raise KeyError(product)
            total=row[0]*qty
            self.db.execute("INSERT INTO sales VALUES(?,?,?,?)",(key,product,qty,total))
        return {"id":key,"total_minor":total}
    def revenue(self):
        return sum(row[0] for row in self.db.execute("SELECT total FROM sales"))
    def close(self): self.db.close()

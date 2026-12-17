"""EX POS v0.1.0: trusted local synthetic sandbox, CAD integer cents."""
import sqlite3
from business.operations import Operations
from supply.store import Supply

def demo_id(value):
    if not isinstance(value, str) or not value.startswith("DEMO-") or not 6 <= len(value) <= 80:
        raise ValueError("Synthetic DEMO- identifier required")
    return value

def positive(value):
    if type(value) is not int or not 1 <= value <= 100_000:
        raise ValueError("Quantity outside demo bounds")
    return value

def tax(cents, bps):
    return (cents * bps + 5000) // 10000

class POS:
    def __init__(self, path):
        if str(path) == ":memory:":
            raise ValueError("Use a disposable local database file")
        self.catalog = Operations(path)
        self.supply = Supply(path)
        self.db = self.supply.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS pos_events(
          id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('SALE','REFUND')),
          pod TEXT NOT NULL REFERENCES pods(id), original TEXT REFERENCES pos_events(id),
          created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS pos_lines(
          event TEXT NOT NULL REFERENCES pos_events(id),
          sku TEXT NOT NULL REFERENCES products(id), qty INTEGER NOT NULL CHECK(qty>0),
          unit INTEGER NOT NULL CHECK(unit>=0), bps INTEGER NOT NULL,
          subtotal INTEGER NOT NULL CHECK(subtotal>=0), tax INTEGER NOT NULL CHECK(tax>=0),
          PRIMARY KEY(event,sku));
        CREATE TABLE IF NOT EXISTS pos_tax(
          sku TEXT PRIMARY KEY REFERENCES products(id), bps INTEGER NOT NULL CHECK(bps BETWEEN 0 AND 10000));
        """)

    def close(self):
        self.catalog.close()
        self.supply.close()

    def set_tax(self, sku, bps):
        demo_id(sku)
        if type(bps) is not int or not 0 <= bps <= 10000:
            raise ValueError("Invalid demo tax rate")
        with self.db:
            self.db.execute("INSERT INTO pos_tax VALUES(?,?) ON CONFLICT(sku) DO UPDATE SET bps=excluded.bps", (sku,bps))

    def stock(self, pod, sku):
        return self.supply.quantity(demo_id(pod), demo_id(sku))

    def _basket(self, basket):
        if not isinstance(basket, dict) or not 1 <= len(basket) <= 50:
            raise ValueError("Basket must contain 1–50 distinct items")
        return sorted((demo_id(sku), positive(qty)) for sku,qty in basket.items())

    def sell(self, key, pod, basket):
        demo_id(key); demo_id(pod)
        items = self._basket(basket)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("INSERT INTO pos_events(id,kind,pod) VALUES(?,'SALE',?)",(key,pod))
            for sku,qty in items:
                row = self.db.execute("SELECT price,bps FROM products JOIN pos_tax ON products.id=pos_tax.sku WHERE id=?",(sku,)).fetchone()
                if row is None: raise ValueError("Unknown SKU or missing tax config")
                unit,bps = row
                if unit > 100_000_000: raise ValueError("Demo price limit")
                changed = self.db.execute("UPDATE stock SET qty=qty-? WHERE pod=? AND sku=? AND qty>=?",(qty,pod,sku,qty)).rowcount
                if not changed: raise ValueError("Insufficient stock")
                sub = unit*qty
                self.db.execute("INSERT INTO pos_lines VALUES(?,?,?,?,?,?,?)",(key,sku,qty,unit,bps,sub,tax(sub,bps)))
        return self.receipt(key)

    def refund(self, key, original, basket):
        demo_id(key); demo_id(original)
        items = self._basket(basket)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT pod FROM pos_events WHERE id=? AND kind='SALE'",(original,)).fetchone()
            if row is None: raise ValueError("Original sale required")
            pod = row[0]
            self.db.execute("INSERT INTO pos_events(id,kind,pod,original) VALUES(?,'REFUND',?,?)",(key,pod,original))
            for sku,qty in items:
                sold = self.db.execute("SELECT qty,unit,bps FROM pos_lines WHERE event=? AND sku=?",(original,sku)).fetchone()
                if sold is None: raise ValueError("SKU not in original sale")
                sold_qty,unit,bps = sold
                # Exclude current event (no line inserted for this SKU yet).
                prior = self.db.execute("SELECT COALESCE(SUM(l.qty),0) FROM pos_lines l JOIN pos_events e ON l.event=e.id WHERE e.original=? AND e.kind='REFUND' AND l.sku=?",(original,sku)).fetchone()[0]
                if prior+qty > sold_qty: raise ValueError("Refund exceeds original quantity")
                # Cumulative rounding means full return reverses original tax exactly.
                delta = tax(unit*(prior+qty),bps)-tax(unit*prior,bps)
                self.db.execute("INSERT INTO pos_lines VALUES(?,?,?,?,?,?,?)",(key,sku,qty,unit,bps,unit*qty,delta))
                self.db.execute("INSERT INTO stock VALUES(?,?,?) ON CONFLICT(pod,sku) DO UPDATE SET qty=qty+excluded.qty",(pod,sku,qty))
        return self.receipt(key)

    def receipt(self,key):
        demo_id(key)
        row = self.db.execute("SELECT kind,pod,original,created FROM pos_events WHERE id=?",(key,)).fetchone()
        if row is None: raise KeyError(key)
        kind,pod,original,created = row
        lines = [dict(zip(("sku","quantity","unit_minor","tax_bps","subtotal_minor","tax_minor"),r))
                 for r in self.db.execute("SELECT sku,qty,unit,bps,subtotal,tax FROM pos_lines WHERE event=? ORDER BY sku",(key,))]
        sub = sum(l["subtotal_minor"] for l in lines); t = sum(l["tax_minor"] for l in lines)
        return {"id":key,"kind":kind,"pod":pod,"original":original,"created_utc":created,
                "currency":"CAD","mode":"SYNTHETIC_ONLY","payment":"SIMULATED",
                "lines":lines,"subtotal_minor":sub,"tax_minor":t,"total_minor":sub+t}

    def report(self,pod):
        demo_id(pod)
        rows = self.db.execute("SELECT e.kind,l.subtotal,l.tax FROM pos_events e JOIN pos_lines l ON e.id=l.event WHERE e.pod=?",(pod,))
        sub=t=0
        for kind,s,a in rows:
            sign = 1 if kind=="SALE" else -1
            sub += sign*s; t += sign*a
        result={"pod":pod,"currency":"CAD","net_sales_minor":sub,"net_tax_minor":t,"net_total_minor":sub+t}
        # Balanced export preview, not a second database write or live ERP posting.
        result["erp_preview"] = {k:v for k,v in {"demo_cash":sub+t,"demo_revenue":-sub,"demo_tax_payable":-t}.items() if v}
        return result

def seed(pos):
    pos.catalog.product("DEMO-SOAP","Synthetic soap",1000)
    pos.catalog.product("DEMO-TAG","Synthetic rounding item",3)
    pos.set_tax("DEMO-SOAP",1300)
    pos.set_tax("DEMO-TAG",1300)
    for pod in ("DEMO-A","DEMO-B"):
        pos.supply.pod(pod,pod)
        for sku in ("DEMO-SOAP","DEMO-TAG"):
            key=pod+"-"+sku
            pos.supply.order(key,pod,"Synthetic supplier",sku,10)
            pos.supply.receive(key)

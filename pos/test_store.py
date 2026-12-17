import sqlite3
import tempfile
import unittest
from pathlib import Path
from pos.store import POS,seed
from erp.ledger import Ledger

class TestPOS(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"pos.sqlite"
        self.p=POS(self.path)
        self.addCleanup(self.p.close)
        seed(self.p)

    def test_sale_tax_stock_report(self):
        s=self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":2,"DEMO-TAG":1})
        self.assertEqual((s["subtotal_minor"],s["tax_minor"],s["total_minor"]),(2003,260,2263))
        self.assertEqual(self.p.stock("DEMO-A","DEMO-SOAP"),8)
        self.assertEqual(self.p.stock("DEMO-B","DEMO-SOAP"),10)
        report=self.p.report("DEMO-A")
        ledger=Ledger(Path(self.tmp.name)/"erp.sqlite")
        self.addCleanup(ledger.close)
        ledger.post("DEMO-POST",report["erp_preview"].items())
        self.assertEqual(ledger.balances(),report["erp_preview"])

    def test_partial_refund_and_price_snapshot(self):
        self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":2})
        self.p.set_tax("DEMO-SOAP",0)
        r=self.p.refund("DEMO-R","DEMO-S",{"DEMO-SOAP":1})
        self.assertEqual(r["total_minor"],1130)
        self.assertEqual(self.p.stock("DEMO-A","DEMO-SOAP"),9)
        self.assertEqual(self.p.report("DEMO-A")["net_total_minor"],1130)

    def test_rounding_conservation(self):
        s=self.p.sell("DEMO-S","DEMO-A",{"DEMO-TAG":3})
        refunds=[self.p.refund("DEMO-R"+str(i),"DEMO-S",{"DEMO-TAG":1}) for i in range(3)]
        self.assertEqual(sum(r["tax_minor"] for r in refunds),s["tax_minor"])
        self.assertEqual(self.p.report("DEMO-A")["net_total_minor"],0)
        self.assertEqual(self.p.stock("DEMO-A","DEMO-TAG"),10)

    def test_oversell_atomic(self):
        with self.assertRaises(ValueError):
            self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":1,"DEMO-TAG":11})
        self.assertEqual(self.p.stock("DEMO-A","DEMO-SOAP"),10)
        with self.assertRaises(KeyError): self.p.receipt("DEMO-S")

    def test_duplicate_sale_and_refund(self):
        self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":2})
        with self.assertRaises(sqlite3.IntegrityError): self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":2})
        self.p.refund("DEMO-R","DEMO-S",{"DEMO-SOAP":1})
        with self.assertRaises(sqlite3.IntegrityError): self.p.refund("DEMO-R","DEMO-S",{"DEMO-SOAP":1})
        self.assertEqual(self.p.stock("DEMO-A","DEMO-SOAP"),9)

    def test_overrefund_atomic(self):
        self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":1,"DEMO-TAG":1})
        with self.assertRaises(ValueError): self.p.refund("DEMO-R","DEMO-S",{"DEMO-SOAP":1,"DEMO-TAG":2})
        self.assertEqual(self.p.stock("DEMO-A","DEMO-SOAP"),9)
        with self.assertRaises(KeyError): self.p.receipt("DEMO-R")

    def test_invalid_quantity_and_id(self):
        for qty in (0,-1,True,1.5,100001):
            with self.assertRaises(ValueError): self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":qty})
        with self.assertRaises(ValueError): self.p.sell("REAL-S","DEMO-A",{"DEMO-SOAP":1})
        with self.assertRaises(ValueError): self.p.set_tax("DEMO-SOAP",-1)

    def test_reopen_persistence(self):
        self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":1})
        another=POS(self.path)
        self.addCleanup(another.close)
        self.assertEqual(another.receipt("DEMO-S")["total_minor"],1130)
        self.assertEqual(another.stock("DEMO-A","DEMO-SOAP"),9)

    def test_wrong_sale_or_sku(self):
        self.p.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":1})
        with self.assertRaises(ValueError): self.p.refund("DEMO-R","DEMO-MISSING",{"DEMO-SOAP":1})
        with self.assertRaises(ValueError): self.p.refund("DEMO-R","DEMO-S",{"DEMO-TAG":1})

if __name__=="__main__": unittest.main()

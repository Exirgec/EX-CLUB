import tempfile
import unittest
from pathlib import Path
from pos.store import POS
from erp.ledger import Ledger
from erp.beauty_bridge import sync, frappe_preview, PREFIX, ACCOUNTS, journal_lines

class BeautyPilot(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.pos=POS(Path(tmp.name)/"pos.sqlite"); self.addCleanup(self.pos.close)
        self.ledger_path=Path(tmp.name)/"ledger.sqlite"
        self.ledger=Ledger(self.ledger_path); self.addCleanup(self.ledger.close)
        self.pod="DEMO-BEAUTY"
        self.pos.catalog.product("DEMO-CREAM","Synthetic cream",2500)
        self.pos.catalog.product("DEMO-GIFT","Synthetic gift",0)
        for sku in ("DEMO-CREAM","DEMO-GIFT"):
            self.pos.set_tax(sku,1300)
        for pod in (self.pod,"DEMO-OTHER"):
            self.pos.supply.pod(pod,pod)
            for sku in ("DEMO-CREAM","DEMO-GIFT"):
                key=pod+sku; self.pos.supply.order(key,pod,"Synthetic",sku,10)
                self.assertTrue(self.pos.supply.receive(key))
    def sale(self):
        return self.pos.sell("DEMO-S",self.pod,{"DEMO-CREAM":2})
    def test_sale_return_and_replay(self):
        self.sale()
        self.assertEqual(sync(self.pos,self.ledger,self.pod)["balances"],
                         {"demo_cash":5650,"demo_revenue":-5000,"demo_tax_payable":-650})
        self.pos.refund("DEMO-R","DEMO-S",{"DEMO-CREAM":1})
        result=sync(self.pos,self.ledger,self.pod)
        self.assertEqual(result["balances"],{"demo_cash":2825,"demo_revenue":-2500,"demo_tax_payable":-325})
        self.assertEqual(result["new_journals"],1)
        self.assertEqual(self.pos.stock(self.pod,"DEMO-CREAM"),9)
        self.assertEqual(sync(self.pos,self.ledger,self.pod)["new_journals"],0)
    def test_pod_isolation(self):
        self.sale()
        self.pos.sell("DEMO-OTHER-S","DEMO-OTHER",{"DEMO-CREAM":1})
        self.assertEqual(sync(self.pos,self.ledger,self.pod)["events"],1)
        self.assertEqual(self.pos.stock("DEMO-OTHER","DEMO-CREAM"),9)
    def test_conflicting_journal(self):
        self.sale()
        self.ledger.post(PREFIX+self.pod+":DEMO-S",[("demo_cash",1),("demo_revenue",-1)])
        with self.assertRaises(ValueError): sync(self.pos,self.ledger,self.pod)
    def test_orphan(self):
        self.ledger.post(PREFIX+self.pod+":DEMO-MISSING",[("demo_cash",1),("demo_revenue",-1)])
        with self.assertRaises(ValueError): sync(self.pos,self.ledger,self.pod)
    def test_reject_mixed_ledger(self):
        self.sale()
        self.ledger.post("aggregate",[("demo_cash",5650),("demo_revenue",-5650)])
        with self.assertRaises(ValueError): sync(self.pos,self.ledger,self.pod)
    def test_zero_value(self):
        self.pos.sell("DEMO-Z",self.pod,{"DEMO-GIFT":1})
        r=sync(self.pos,self.ledger,self.pod)
        self.assertEqual((r["zero_events"],r["new_journals"],r["balances"]),(1,0,{}))
    def test_restart(self):
        self.sale(); sync(self.pos,self.ledger,self.pod)
        another=Ledger(self.ledger_path); self.addCleanup(another.close)
        self.assertEqual(sync(self.pos,another,self.pod)["new_journals"],0)
    def test_full_reversal(self):
        self.sale()
        self.pos.refund("DEMO-R","DEMO-S",{"DEMO-CREAM":2})
        self.assertEqual(sync(self.pos,self.ledger,self.pod)["balances"],{})
        self.assertEqual(self.pos.stock(self.pod,"DEMO-CREAM"),10)
    def test_frappe_preview(self):
        sale=self.sale()
        mapping={a:"DEMO-"+a for a in ACCOUNTS}
        p=frappe_preview(sale,"DEMO-EXIR-BEAUTY",mapping)
        self.assertEqual(p["docstatus"],0)
        self.assertEqual(p["accounts"][0]["debit_in_account_currency"],"56.50")
        with self.assertRaises(ValueError): frappe_preview(sale,"REAL",mapping)
        with self.assertRaises(ValueError): frappe_preview(sale,"DEMO-EXIR-BEAUTY",{})
    def test_reject_non_demo_receipt(self):
        r=self.sale(); r["payment"]="LIVE"
        with self.assertRaises(ValueError): journal_lines(r)

if __name__=="__main__": unittest.main()

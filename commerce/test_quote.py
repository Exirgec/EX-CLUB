import tempfile
import unittest
from pathlib import Path
from pos.store import POS, seed
from erp.ledger import Ledger
from commerce.quote import quote, journal_preview

class ExirPilot(unittest.TestCase):
    def test_exir_internal(self):
        with tempfile.TemporaryDirectory() as d:
            p=POS(Path(d)/"pos.db")
            l=Ledger(Path(d)/"erp.db")
            try:
                seed(p)
                sale=p.sell("DEMO-EXIR-SALE","DEMO-A",{"DEMO-SOAP":2})
                q=quote(sale["subtotal_minor"],500,500,800,7500)
                self.assertEqual(q["total"],2808)
                self.assertEqual(q["usd_preview"],2106)
                l.post("DEMO-EXIR-QUOTE",journal_preview(q))
                self.assertEqual(sum(l.balances().values()),0)
                self.assertEqual(p.stock("DEMO-A","DEMO-SOAP"),8)
                p.refund("DEMO-EXIR-RETURN","DEMO-EXIR-SALE",{"DEMO-SOAP":2})
                self.assertEqual(p.stock("DEMO-A","DEMO-SOAP"),10)
                l.post("DEMO-EXIR-REVERSAL",[(a,-n) for a,n in journal_preview(q)])
                self.assertTrue(all(n==0 for n in l.balances().values()))
            finally:
                p.close()
                l.close()
    def test_invalid(self):
        for args in [(-1,0,0,0,7500),(1,0,10001,0,7500),(1,0,0,0,0),(True,0,0,0,7500)]:
            with self.assertRaises(ValueError): quote(*args)
    def test_rounding(self):
        self.assertEqual(quote(1,0,5000,0,10000)["duty"],1)

if __name__ == "__main__": unittest.main()

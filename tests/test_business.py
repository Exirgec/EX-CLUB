import unittest
import sqlite3
from erp.ledger import Ledger
from crm.store import CRM

class BusinessTests(unittest.TestCase):
    def test_balanced(self):
        l=Ledger(":memory:")
        self.addCleanup(l.close)
        l.post("1",[("cash",100),("sales",-100)])
        self.assertEqual(l.balances(),{"cash":100,"sales":-100})
        with self.assertRaises(ValueError):
            l.post("2",[("cash",100),("sales",-99)])
        with self.assertRaises(sqlite3.IntegrityError):
            l.post("1",[("cash",100),("sales",-100)])
        self.assertEqual(l.balances()["cash"],100)
    def test_contact(self):
        c=CRM(":memory:")
        self.addCleanup(c.close)
        c.add_contact("c1","Synthetic customer")
        c.record("i1","c1","Synthetic inquiry")
        self.assertEqual(c.history("c1"),[("i1","Synthetic inquiry")])
        with self.assertRaises(sqlite3.IntegrityError):
            c.record("i2","missing","note")

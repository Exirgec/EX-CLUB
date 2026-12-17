import unittest
import sqlite3
from business.operations import Operations
class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.o=Operations(":memory:")
        self.addCleanup(self.o.close)
    def test_staff(self):
        self.o.hire("s1","Synthetic staff","sales")
        with self.assertRaises(ValueError): self.o.hire("s2","","sales")
    def test_sale(self):
        self.o.product("p1","Synthetic product",369)
        self.assertEqual(self.o.sale("s1","p1",3)["total_minor"],1107)
        with self.assertRaises(sqlite3.IntegrityError): self.o.sale("s1","p1",3)
        self.assertEqual(self.o.revenue(),1107)
    def test_invalid(self):
        with self.assertRaises(ValueError): self.o.product("p1","Product",-1)
        with self.assertRaises(KeyError): self.o.sale("s1","missing",1)
        with self.assertRaises(ValueError): self.o.sale("s2","missing",0)

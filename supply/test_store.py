import unittest
from supply.store import Supply
class SupplyTests(unittest.TestCase):
    def setUp(self):
        self.s=Supply(":memory:")
        self.addCleanup(self.s.close)
        self.s.pod("a","Synthetic A")
        self.s.pod("b","Synthetic B")
    def test_receipt(self):
        self.s.order("o","a","supplier","sku",10)
        self.assertTrue(self.s.receive("o"))
        self.assertFalse(self.s.receive("o"))
        self.assertEqual(self.s.quantity("a","sku"),10)
        self.assertEqual(self.s.quantity("b","sku"),0)
    def test_issue(self):
        self.s.order("o","a","supplier","sku",10)
        self.s.receive("o")
        self.assertFalse(self.s.issue("a","sku",11))
        self.assertTrue(self.s.issue("a","sku",3))
        self.assertEqual(self.s.quantity("a","sku"),7)
    def test_invalid(self):
        with self.assertRaises(ValueError): self.s.order("o","a","supplier","sku",0)
        with self.assertRaises(KeyError): self.s.receive("missing")

import unittest
from m2m.board import Board

class BoardTests(unittest.TestCase):
    def setUp(self):
        self.b = Board(":memory:")
        self.addCleanup(self.b.close)
        self.b.add("a","Design","GPTi")
        self.b.add("b","Build","Worki")
    def test_dependency(self):
        self.b.depend("b","a")
        self.assertFalse(self.b.start("b"))
        self.assertTrue(self.b.start("a"))
        self.assertTrue(self.b.finish("a","receipt"))
        self.assertTrue(self.b.start("b"))
    def test_cycle(self):
        self.b.depend("b","a")
        with self.assertRaises(ValueError):
            self.b.depend("a","b")
    def test_evidence(self):
        self.assertTrue(self.b.start("a"))
        with self.assertRaises(ValueError):
            self.b.finish("a"," ")
        self.assertTrue(self.b.finish("a","receipt"))
    def test_duplicate_start(self):
        self.assertTrue(self.b.start("a"))
        self.assertFalse(self.b.start("a"))

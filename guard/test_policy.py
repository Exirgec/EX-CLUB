import unittest
from guard.policy import Guard
from pilot.gate import Pilot
from phoenix.engine import Queue
from box.store import Box

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.g = Guard({"chair":{"guard.stop","guard.revoke","approve"},"worker":{"submit"}})
    def test_default_deny(self):
        with self.assertRaises(PermissionError):
            self.g.require("unknown","submit")
    def test_revoke(self):
        self.g.revoke("chair","worker")
        with self.assertRaises(PermissionError):
            self.g.require("worker","submit")
    def test_stop(self):
        with self.assertRaises(PermissionError):
            self.g.stop("worker")
        self.g.stop("chair")
        with self.assertRaises(PermissionError):
            self.g.require("chair","approve")
    def test_pilot(self):
        q,b = Queue(":memory:"),Box(":memory:")
        self.addCleanup(q.close)
        self.addCleanup(b.close)
        p = Pilot(q,b,{"chair"})
        job = self.g.perform("worker","submit",p.propose,"demo",{"kind":"health"})
        with self.assertRaises(PermissionError):
            self.g.perform("worker","approve",p.approve,job,"worker")
        self.assertEqual(q.status(job)[0],"held")
        self.assertTrue(self.g.perform("chair","approve",p.approve,job,"chair"))

import unittest
from phoenix.engine import Queue
from phoenix.worker import run_once
from box.store import Box
from pilot.gate import Pilot

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.q = Queue(":memory:")
        self.b = Box(":memory:")
        self.addCleanup(self.q.close)
        self.addCleanup(self.b.close)
        self.p = Pilot(self.q,self.b,{"chair"})
    def test_approval(self):
        job = self.p.propose("demo",{"kind":"health"})
        self.assertFalse(run_once(self.q))
        with self.assertRaises(PermissionError):
            self.p.approve(job,"worker")
        self.assertTrue(self.p.approve(job,"chair"))
        self.assertTrue(run_once(self.q))
        self.assertEqual(self.q.status(job)[0],"done")
        self.assertTrue(self.b.get(job)["value"]["accepted"])
        self.assertFalse(self.p.approve(job,"chair"))
    def test_unknown_handler(self):
        with self.assertRaises(ValueError):
            self.p.propose("bad",{"kind":"shell"})

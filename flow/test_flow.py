import tempfile
import unittest
from pathlib import Path
from phoenix.engine import Queue
from phoenix.worker import run_once
from flow.engine import Flow

class FlowTests(unittest.TestCase):
    def test_restart_and_sequence(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d)/"queue.db")
            steps = [{"kind":"health"},{"kind":"sha256","text":"EXIR"}]
            q = Queue(path)
            first = Flow(q).advance("demo", steps)
            self.assertEqual(first["step"],0)
            self.assertTrue(run_once(q))
            q.close()
            q = Queue(path)
            try:
                second = Flow(q).advance("demo",steps)
                self.assertEqual(second["step"],1)
                self.assertTrue(run_once(q))
                self.assertEqual(Flow(q).advance("demo",steps)["state"],"done")
                self.assertFalse(run_once(q))
            finally:
                q.close()
    def test_failure_stops(self):
        q = Queue(":memory:")
        self.addCleanup(q.close)
        steps = [{"kind":"sha256"},{"kind":"health"}]
        Flow(q).advance("bad",steps)
        run_once(q)
        self.assertEqual(Flow(q).advance("bad",steps)["state"],"failed")
        self.assertFalse(run_once(q))
    def test_unknown_handler(self):
        q = Queue(":memory:")
        self.addCleanup(q.close)
        with self.assertRaises(ValueError):
            Flow(q).advance("bad",[{"kind":"shell"}])
        self.assertFalse(run_once(q))

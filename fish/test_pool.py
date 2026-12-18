import tempfile
import unittest
import json
from pathlib import Path
from phoenix.engine import Queue
from fish.pool import smoke

class PoolTests(unittest.TestCase):
    def test_durable_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "queue.db")
            q = Queue(path)
            try:
                state, attempts, receipt = smoke(q, lambda *a: {"status": 200, "text": "fish"})
                self.assertEqual((state, attempts), ("done", 1))
                self.assertEqual(json.loads(receipt)["characters"], 4)
                key = q.db.execute("SELECT id FROM jobs").fetchone()[0]
            finally:
                q.close()
            q = Queue(path)
            try:
                self.assertEqual(q.status(key)[0], "done")
            finally:
                q.close()

    def test_failure(self):
        with tempfile.TemporaryDirectory() as d:
            q = Queue(str(Path(d) / "queue.db"))
            try:
                with self.assertRaises(RuntimeError):
                    smoke(q, lambda *a: {"status": 403, "text": ""})
                self.assertEqual(q.db.execute("SELECT state FROM jobs").fetchone()[0], "failed")
            finally:
                q.close()

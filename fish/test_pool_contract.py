"""Development-only synthetic contract checks; no live agent or credentials."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from phoenix.engine import Queue
from fish.pool import smoke

class PoolContractTests(unittest.TestCase):
    def test_receipt_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            q = Queue(str(Path(directory) / "queue.db"))
            try:
                state, attempts, raw = smoke(q, lambda *args: {"status": 200, "text": "phoenix"})
                self.assertEqual((state, attempts), ("done", 1))
                self.assertEqual(json.loads(raw), {
                    "kind": "fish.read", "status": 200, "characters": 7,
                    "sha256": hashlib.sha256(b"phoenix").hexdigest()
                })
            finally:
                q.close()

    def test_lost_lease_never_reports_success(self):
        with tempfile.TemporaryDirectory() as directory:
            q = Queue(str(Path(directory) / "queue.db"))
            try:
                with patch.object(q, "complete", return_value=False):
                    with self.assertRaisesRegex(RuntimeError, "Lease lost"):
                        smoke(q, lambda *args: {"status": 200, "text": "phoenix"})
                self.assertNotEqual(q.db.execute("SELECT state FROM jobs").fetchone()[0], "done")
            finally:
                q.close()

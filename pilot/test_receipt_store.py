import tempfile
import unittest
from pathlib import Path
from receipt_store import ReceiptStore

class ReceiptTests(unittest.TestCase):
    def test_reopen_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "receipts.db"
            a = ReceiptStore(p)
            first = a.put("job", {"status":"HOLD"})
            a.close()
            b = ReceiptStore(p)
            self.assertEqual(first, b.put("job", {"status":"HOLD"}))
            with self.assertRaises(ValueError):
                b.put("job", {"status":"READY"})
            b.close()

    def test_two_connections(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "receipts.db"
            a, b = ReceiptStore(p), ReceiptStore(p)
            self.assertEqual(a.put("same", {"n":1}), b.put("same", {"n":1}))
            self.assertEqual(a.db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 1)
            a.close()
            b.close()

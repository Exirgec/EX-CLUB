import tempfile
import unittest
from pathlib import Path
from phoenix.engine import Queue

class PhoenixTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "queue.db"
        self.q = Queue(self.path)
    def tearDown(self):
        self.q.close()
        self.tmp.cleanup()
    def test_approval(self):
        self.q.submit("a", {}, approval=True)
        self.assertIsNone(self.q.claim())
        self.assertTrue(self.q.approve("a"))
        self.assertEqual(self.q.claim()[0], "a")
    def test_duplicate(self):
        self.q.submit("a", {})
        self.q.submit("a", {})
        with self.assertRaises(ValueError):
            self.q.submit("a", {"different": True})
        self.q.claim()
        self.assertIsNone(self.q.claim())
    def test_restart(self):
        self.q.submit("a", {})
        self.q.close()
        self.q = Queue(self.path)
        self.assertEqual(self.q.claim()[0], "a")
    def test_receipt(self):
        self.q.submit("a", {})
        key, _, token = self.q.claim()
        self.assertFalse(self.q.complete(key, "wrong", {"ok": True}))
        with self.assertRaises(ValueError):
            self.q.complete(key, token, {})
        self.assertTrue(self.q.complete(key, token, {"ok": True}))
        self.assertEqual(self.q.status(key)[0], "done")
    def test_exhaustion(self):
        self.q.submit("a", {}, max_attempts=1)
        key, _, token = self.q.claim()
        self.assertTrue(self.q.fail(key, token, "failure", retry_safe=True))
        self.assertEqual(self.q.status(key)[0], "failed")
    def test_expiry(self):
        self.q.submit("a", {})
        self.q.claim()
        self.q.db.execute("UPDATE jobs SET lease=0")
        self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.status("a")[0], "uncertain")

if __name__ == "__main__":
    unittest.main()

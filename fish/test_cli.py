import unittest
import hashlib
from fish.__main__ import execute

class CLITests(unittest.TestCase):
    def test_receipt(self):
        def reader(url, allowed):
            self.assertEqual(allowed, ["https://example.com"])
            return {"status": 200, "text": "hello"}
        receipt = execute("https://example.com", ["https://example.com"], reader)
        self.assertEqual(receipt["sha256"], hashlib.sha256(b"hello").hexdigest())
        self.assertEqual(receipt["characters"], 5)
        self.assertNotIn("text", receipt)

    def test_failure(self):
        with self.assertRaises(RuntimeError):
            execute("https://example.com", ["https://example.com"],
                    lambda *args: {"status": 403, "text": ""})

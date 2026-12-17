import unittest
import tempfile
from pathlib import Path
from box.store import Box

class BoxTests(unittest.TestCase):
    def test_versions_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d)/"box.db")
            b = Box(path)
            self.assertEqual(b.put("mission",{"state":"pending"})["version"],1)
            self.assertEqual(b.put("mission",{"state":"done"})["version"],2)
            b.close()
            b = Box(path)
            try:
                self.assertEqual(b.get("mission",1)["value"]["state"],"pending")
                self.assertEqual(b.get("mission")["value"]["state"],"done")
            finally:
                b.close()
    def test_corruption(self):
        b = Box(":memory:")
        self.addCleanup(b.close)
        b.put("receipt",{"ok":True})
        b.db.execute("UPDATE records SET body='{}'")
        with self.assertRaises(ValueError):
            b.get("receipt")
    def test_missing(self):
        b = Box(":memory:")
        self.addCleanup(b.close)
        with self.assertRaises(KeyError):
            b.get("missing")

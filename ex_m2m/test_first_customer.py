import json
import tempfile
from pathlib import Path
import unittest

from .first_customer import run

class FirstCustomerTest(unittest.TestCase):
    def test_import_preserves_source_and_rejects_existing_db(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "snapshot.json"
            db = Path(d) / "private.sqlite"
            source.write_text(json.dumps({
                "pagination": {"has_more": False},
                "items": [
                    {"id": "a", "name": "Synthetic task A", "column_values": {"status": "Stuck"}},
                    {"id": "b", "name": "Synthetic task B", "column_values": {"status": "Not Started"}}
                ]
            }))
            before = source.read_bytes()
            result = run(source, db)
            self.assertEqual(result["persistent_receipts_verified"], 2)
            self.assertTrue(result["dependency_checked"])
            self.assertTrue(result["wrong_actor_denied"])
            self.assertFalse(result["independent_agents_verified"])
            self.assertFalse(result["production_approval"])
            self.assertEqual(source.read_bytes(), before)
            with self.assertRaises(AssertionError):
                run(source, db)

    def test_partial_and_duplicate_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "snapshot.json"
            db = Path(d) / "private.sqlite"
            item = {"id": "a", "name": "Synthetic task"}
            for snapshot in [
                {"pagination":{"has_more":True},"items":[item]},
                {"pagination":{"has_more":False},"items":[item,item]},
            ]:
                source.write_text(json.dumps(snapshot))
                with self.assertRaises(AssertionError):
                    run(source, db)
                self.assertFalse(db.exists())

if __name__ == "__main__":
    unittest.main()

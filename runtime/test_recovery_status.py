"""Read-only recovery status tests with synthetic jobs."""
import tempfile
import unittest
from pathlib import Path
from phoenix.engine import Queue
from runtime.recovery_status import inspect

class RecoveryStatusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "queue.sqlite"
        self.q = Queue(str(self.path))
        self.addCleanup(self.q.close)
    def test_held_no_mutation(self):
        self.q.submit("held", {"kind":"health"}, approval=True)
        self.assertEqual(inspect(self.path,"held")["next_action"],"HOLD")
        self.assertEqual(self.q.status("held")[0],"held")
    def test_completed_no_replay(self):
        self.q.submit("done", {"kind":"health"})
        key, _, token = self.q.claim()
        self.assertTrue(self.q.complete(key,token,{"status":"ok"}))
        self.assertEqual(inspect(self.path,"done")["next_action"],"PRESERVE_COMPLETED")
        self.assertEqual(self.q.status("done")[1],1)
    def test_expired_safe_only(self):
        self.q.submit("safe", {"kind":"sha256","text":"a"})
        self.q.claim()
        self.q.db.execute("UPDATE jobs SET lease=0 WHERE id='safe'")
        self.assertEqual(inspect(self.path,"safe")["next_action"],"EXISTING_RECOVERY_ELIGIBLE")
        self.assertEqual(self.q.status("safe")[0],"running")
    def test_uncertain_external_not_replayed(self):
        self.q.submit("external", {"kind":"external"})
        self.q.claim()
        self.q.db.execute("UPDATE jobs SET lease=0 WHERE id='external'")
        self.assertEqual(inspect(self.path,"external")["next_action"],"RECONCILE_NO_REPLAY")
    def test_missing_db_and_mission(self):
        missing = self.path.parent / "missing.sqlite"
        with self.assertRaises(FileNotFoundError):
            inspect(missing,"missing")
        self.assertFalse(missing.exists())
        self.assertEqual(inspect(self.path,"missing")["state"],"not_found")

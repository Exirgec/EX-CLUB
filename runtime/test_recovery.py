import unittest
from phoenix.engine import Queue
from phoenix.worker import run_once
from runtime.recovery import recover
class RecoveryTests(unittest.TestCase):
    def test_replay(self):
        q=Queue(":memory:")
        self.addCleanup(q.close)
        q.submit("safe",{"kind":"health"})
        q.claim()
        q.db.execute("UPDATE jobs SET lease=0 WHERE id='safe'")
        self.assertEqual(recover(q),1)
        self.assertEqual(q.status("safe")[0],"pending")
        self.assertEqual(recover(q),0)
    def test_limits(self):
        q=Queue(":memory:")
        self.addCleanup(q.close)
        for key,payload,limit in [("a",{"kind":"external"},3),("b",{"kind":"health"},1)]:
            q.submit(key,payload,max_attempts=limit)
            q.claim()
            q.db.execute("UPDATE jobs SET lease=0 WHERE id=?",(key,))
        self.assertEqual(recover(q),0)
        self.assertEqual(q.status("a")[0],"uncertain")
        self.assertEqual(q.status("b")[0],"uncertain")
    def test_worker_recovers_expired_pure_job(self):
        q=Queue(":memory:")
        self.addCleanup(q.close)
        q.submit("safe",{"kind":"health"})
        q.claim()
        q.db.execute("UPDATE jobs SET lease=0 WHERE id='safe'")
        self.assertTrue(run_once(q))
        self.assertEqual(q.status("safe")[0],"done")
        self.assertFalse(run_once(q))

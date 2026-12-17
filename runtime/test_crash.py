import os
import subprocess
import sys
import tempfile
import time
import unittest
from phoenix.engine import Queue

class CrashTests(unittest.TestCase):
    def test_abrupt_exit(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"queue.db")
            q=Queue(path)
            q.submit("interrupted",{"kind":"health"})
            q.submit("waiting",{"kind":"health"},approval=True)
            q.close()
            code="import os,sys; from phoenix.engine import Queue; q=Queue(sys.argv[1]); assert q.claim(.1); os._exit(17)"
            p=subprocess.run([sys.executable,"-c",code,path],timeout=5)
            self.assertEqual(p.returncode,17)
            time.sleep(.2)
            q=Queue(path)
            try:
                self.assertIsNone(q.claim())
                self.assertEqual(q.status("interrupted")[0],"uncertain")
                self.assertEqual(q.status("waiting")[0],"held")
                q.approve("waiting")
                job=q.claim()
                self.assertEqual(job[0],"waiting")
                self.assertTrue(q.complete(job[0],job[2],{"status":"ok"}))
            finally:
                q.close()

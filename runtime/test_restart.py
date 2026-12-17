import os
import subprocess
import sys
import tempfile
import time
import unittest
from phoenix.engine import Queue

class RestartTests(unittest.TestCase):
    def test_persistent_job(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"queue.db")
            q=Queue(path)
            q.submit("first",{"kind":"health"})
            q.close()
            for key in ("first","second"):
                q=Queue(path)
                if key=="second": q.submit(key,{"kind":"health"})
                q.close()
                p=subprocess.Popen([sys.executable,"-m","runtime.service","--db",path])
                try:
                    deadline=time.monotonic()+10
                    while time.monotonic()<deadline:
                        q=Queue(path)
                        state=q.status(key)[0]
                        q.close()
                        if state=="done": break
                        time.sleep(.1)
                    self.assertEqual(state,"done")
                finally:
                    p.terminate()
                    try: p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()

import threading
import unittest
from unittest.mock import patch
from runtime.service import serve

class RuntimeTests(unittest.TestCase):
    def test_recovery(self):
        stop=threading.Event()
        calls=[]
        def work(queue):
            calls.append(1)
            if len(calls)==1: raise RuntimeError("Synthetic failure")
            if len(calls)==3: stop.set()
            return True
        with patch("runtime.service.run_once",side_effect=work):
            serve(":memory:",stop,poll=.001,max_backoff=.004)
        self.assertEqual(len(calls),3)
    def test_pre_stopped(self):
        stop=threading.Event()
        stop.set()
        with patch("runtime.service.Queue") as q:
            serve(":memory:",stop)
            q.assert_not_called()

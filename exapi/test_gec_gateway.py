import base64
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from exapi import gec_gateway as g


class Gateway(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        key = tmp.name+'/key'
        subprocess.run(['openssl','genrsa','-out',key,'2048'],check=True,capture_output=True)
        os.chmod(key,0o600)
        env = patch.dict(os.environ,GEC_APP_CLIENT_ID='fixture',GEC_APP_KEY_FILE=key)
        env.start()
        self.addCleanup(env.stop)
        self.permissions = {'contents':'read','metadata':'read'}
        self.count = 1
        self.revoked = False
        self.data = (Path(__file__).resolve().parents[1]/'missions/EXIR-RELAY-001/mission.json').read_bytes()

    def call(self,path,auth,payload=None,method=None):
        if path == g.REPO+'/installation':
            self.assertEqual(len(auth.split('.')),3)
            return dict(account={'id':182644410},id=42,repository_selection='selected',
                        app_slug='exir-gec-gateway',permissions=self.permissions)
        if path == '/app/installations/42/access_tokens':
            self.assertEqual(payload,dict(repository_ids=[1499393399],permissions={'contents':'read'}))
            return dict(token='fixture')
        self.assertEqual(auth,'fixture')
        if path == '/installation/repositories':
            return dict(total_count=self.count,repositories=[{'id':1499393399}])
        if path == g.REPO+g.MISSION:
            return dict(content=base64.b64encode(self.data),sha=g.BLOB)
        self.assertEqual((path,method),('/installation/token','DELETE'))
        self.revoked = True

    def test_read(self):
        result = g.check(self.call)
        self.assertTrue(result['app_read'] and self.revoked)
        self.assertFalse(result['independent_worker_verified'])

    def test_excess(self):
        self.permissions['contents']='write'
        self.assertRaises(ValueError,g.check,self.call)

    def test_scope(self):
        self.count=2
        self.assertRaises(ValueError,g.check,self.call)
        self.assertTrue(self.revoked)

    def test_tamper(self):
        self.data+=b' '
        self.assertRaises(ValueError,g.check,self.call)
        self.assertTrue(self.revoked)

    def test_key(self):
        os.chmod(os.environ['GEC_APP_KEY_FILE'],0o644)
        self.assertRaises(PermissionError,g.check,self.call)

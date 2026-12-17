"""Synthetic unit fixtures only; never actual RELAY-001 receipts."""
import hashlib
import json
import unittest
from runtime.relay_verify import verify

def raw(value):
    return json.dumps(value, sort_keys=True).encode()

class RelayVerifierTests(unittest.TestCase):
    def setUp(self):
        self.m = raw({"mission_id":"EXIR-RELAY-001", "step1":{"agent":"TEST_ONLY_A"}, "step2":{"agent":"TEST_ONLY_B"}})
        self.c = "1"*40
        self.a = {"mission_id":"EXIR-RELAY-001","step":1,"agent":"TEST_ONLY_A","claimed_at_utc":"2026-01-01T00:00:00Z",
                  "completed_at_utc":"2026-01-01T00:01:00Z","mission_sha256":hashlib.sha256(self.m).hexdigest(),
                  "previous_receipt_sha256":None,"previous_receipt_commit":None,"output":"synthetic","human_relay":False,
                  "human_approval":False,"status":"success"}
        self.b = dict(self.a,step=2,agent="TEST_ONLY_B",claimed_at_utc="2026-01-01T00:02:00Z",
                      completed_at_utc="2026-01-01T00:03:00Z",previous_receipt_sha256=hashlib.sha256(raw(self.a)).hexdigest(),
                      previous_receipt_commit=self.c)
    def run_check(self):
        return verify(self.m,raw(self.a),raw(self.b),self.c)
    def test_only_structural(self):
        result = self.run_check()
        self.assertEqual(result["status"],"STRUCTURAL_PASS_ONLY")
        self.assertTrue(result["independent_audit_required"])
    def test_tampered_bytes(self):
        self.a["output"]="changed"
        with self.assertRaises(ValueError): self.run_check()
    def test_wrong_commit(self):
        self.b["previous_receipt_commit"]="2"*40
        with self.assertRaises(ValueError): self.run_check()
    def test_human_relay(self):
        self.b["human_relay"]=True
        with self.assertRaises(ValueError): self.run_check()
    def test_declared_agent_mismatch(self):
        self.b["agent"]="TEST_ONLY_A"
        with self.assertRaises(ValueError): self.run_check()
    def test_reverse_time(self):
        self.b["claimed_at_utc"]="2026-01-01T00:00:00Z"
        with self.assertRaises(ValueError): self.run_check()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            verify(self.m,b'{"step":1,"step":2}',raw(self.b),self.c)

import copy
import unittest
from box.store import Box
from pilot.gate import Pilot
from phoenix.engine import Queue


class SourceLockTests(unittest.TestCase):
    def setUp(self):
        self.box = Box(":memory:")
        self.queue = Queue(":memory:")
        self.addCleanup(self.box.close)
        self.addCleanup(self.queue.close)
        self.row = dict(reachable=True,tenant="demo",topic="active_domains",
                        complete=True,conflict=False,status="APPROVED",registry_revision="r2",
                        directive_id="demo-rule",directive_revision="v2",original_text="synthetic",
                        source_id="demo-source",source_revision="s2",clause="demo-clause",
                        amendments_complete=True,verified_clause=True,can_disclose=True,
                        value=["a.example","b.example"])
        self.calls = 0

    def read(self, tenant, topic):
        self.calls += 1
        return copy.deepcopy(self.row)

    def pilot(self, read=None):
        return Pilot(self.queue,self.box,{"demo-chair"},registry_reader=read or self.read)

    def check_hold(self, expected, read=None):
        result = self.pilot(read).answer("demo","active_domains")
        self.assertEqual(result["status"],expected)
        self.assertNotIn("value",result)
        self.assertNotIn("count",result)
        self.assertEqual(self.box.get(result["receipt"]["name"])["value"]["status"],expected)

    def test_fresh_read_and_derived_count(self):
        p = self.pilot()
        result = p.answer("demo","active_domains")
        self.assertEqual((result["status"],result["count"],self.calls),("READY",2,2))
        self.row.update(value=["a.example"],registry_revision="r3")
        self.assertEqual(p.answer("demo","active_domains")["count"],1)
        self.assertEqual(self.calls,4)

    def test_unavailable_default(self):
        self.assertEqual(Pilot(self.queue,self.box,{"demo-chair"}).answer("demo","active_domains")["status"],"HOLD_REGISTRY")

    def test_connector_failure(self):
        def broken(*args): raise OSError("offline")
        self.check_hold("HOLD_REGISTRY",broken)

    def test_open_draft_and_hold(self):
        for state in ("OPEN","DRAFT","HOLD","SUPERSEDED"):
            self.row["status"]=state
            self.check_hold("HOLD_AUTHORITY")

    def test_conflict_and_incomplete(self):
        self.row["conflict"]=True
        self.check_hold("HOLD_SOURCE")
        self.row.update(conflict=False,complete=False)
        self.check_hold("HOLD_SOURCE")

    def test_no_original_or_amendments(self):
        self.row["original_text"]=""
        self.check_hold("HOLD_SOURCE")
        self.row.update(original_text="synthetic",amendments_complete=False)
        self.check_hold("HOLD_SOURCE")

    def test_scope(self):
        self.row["tenant"]="other"
        self.check_hold("HOLD_SCOPE")
        self.row.update(tenant="demo",topic="unrelated")
        self.check_hold("HOLD_SCOPE")

    def test_evidence_and_permission(self):
        self.row["verified_clause"]=False
        self.check_hold("HOLD_EVIDENCE")
        self.row.update(verified_clause=True,can_disclose=False)
        self.check_hold("HOLD_PERMISSION")

    def test_no_hardcoded_count(self):
        for value in (7,["a.example","a.example"],[],["oops"]):
            self.row["value"]=value
            self.check_hold("HOLD_EVIDENCE")

    def test_change_between_reads(self):
        def changed(*args):
            data=self.read(*args)
            if self.calls==2: data["source_revision"]="s3"
            return data
        self.check_hold("HOLD_CHANGED",changed)

    def test_revoked_between_reads(self):
        def revoked(*args):
            data=self.read(*args)
            if self.calls==2: data["status"]="HOLD"
            return data
        self.check_hold("HOLD_AUTHORITY",revoked)

    def test_receipt_failure(self):
        self.box.close()
        result=self.pilot().answer("demo","active_domains")
        self.assertEqual(result,{"status":"HOLD_RECEIPT"})

    def test_receipt_has_no_private_fact(self):
        r=self.pilot().answer("demo","active_domains")
        self.assertNotIn("a.example",str(self.box.get(r["receipt"]["name"])["value"]))

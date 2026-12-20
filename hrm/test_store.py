import os
import sqlite3
import tempfile
import unittest
from hrm.store import HRM, ROLES, demo, demo_guard

class HRMTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "demo.sqlite")
        self.h = HRM(self.path, demo_guard())
    def tearDown(self):
        self.h.close()
        self.temp.cleanup()
    def proposal(self):
        return self.h.propose("operator", "DEMO-P", "DEMO-M", "employee", "research", "gec", 3000)
    def activate(self):
        self.proposal()
        for role in ROLES:
            self.h.vote(role, "DEMO-P", "approve")
        self.h.activate("operator", "DEMO-P")
    def test_demo(self):
        r = demo()
        self.assertEqual(len(r["members"]), 4)
        self.assertEqual([m["gross_estimate_cents"] for m in r["members"]], [6000,10000,0,0])
        self.assertFalse(r["payment_executed"])
    def test_four_votes(self):
        self.proposal()
        for role in ROLES[:3]:
            self.h.vote(role, "DEMO-P", "approve")
        with self.assertRaises(PermissionError):
            self.h.activate("operator", "DEMO-P")
        self.h.vote(ROLES[3], "DEMO-P", "approve")
        self.assertTrue(self.h.activate("operator", "DEMO-P"))
        self.assertEqual(self.h.db.execute("SELECT id FROM staff").fetchone(), ("DEMO-M",))
        self.assertFalse(self.h.activate("operator", "DEMO-P"))
    def test_veto(self):
        self.proposal()
        self.h.vote("chair", "DEMO-P", "veto")
        with self.assertRaises(PermissionError):
            self.h.activate("operator", "DEMO-P")
        with self.assertRaises(ValueError):
            self.h.vote("ceo", "DEMO-P", "approve")
    def test_permissions(self):
        with self.assertRaises(PermissionError):
            self.h.propose("auditor", "DEMO-P", "DEMO-M", "employee", "research", "gec")
        with self.assertRaises(PermissionError):
            self.h.report("anonymous")
        self.proposal()
        with self.assertRaises(PermissionError):
            self.h.vote("operator", "DEMO-P", "approve")
    def test_validation(self):
        for member, kind, rate in [("real", "employee", 1), ("DEMO-M", "agent", 1), ("DEMO-M", "employee", -1), ("DEMO-M", "employee", True)]:
            with self.assertRaises(ValueError):
                self.h.propose("operator","DEMO-P",member,kind,"research","gec",rate)
    def test_idempotent_and_conflict(self):
        self.assertTrue(self.proposal())
        self.assertFalse(self.proposal())
        with self.assertRaises(ValueError):
            self.h.propose("operator","DEMO-P","DEMO-M","employee","research","gec",1)
        self.h.vote("chair","DEMO-P","approve")
        self.assertFalse(self.h.vote("chair","DEMO-P","approve"))
    def test_time_and_calculation(self):
        self.activate()
        self.assertTrue(self.h.log_time("operator","DEMO-T","DEMO-M","2026-12-17",90))
        self.assertFalse(self.h.log_time("operator","DEMO-T","DEMO-M","2026-12-17",90))
        with self.assertRaises(ValueError):
            self.h.log_time("operator","DEMO-T2","DEMO-M","2026-12-17",1400)
        self.assertEqual(self.h.report("auditor")["members"][0]["gross_estimate_cents"],4500)
    def test_unapproved_time(self):
        self.proposal()
        with self.assertRaises(sqlite3.IntegrityError):
            self.h.log_time("operator","DEMO-T","DEMO-M","2026-12-17",60)
    def test_persistence(self):
        self.activate()
        self.h.log_time("operator","DEMO-T","DEMO-M","2026-12-17",60)
        self.h.close()
        self.h = HRM(self.path, demo_guard())
        self.assertEqual(self.h.report("auditor")["members"][0]["minutes"],60)
        self.assertEqual(self.h.report("auditor")["audit_events"],7)
    def test_atomic_duplicate_staff(self):
        self.h.ops.hire("DEMO-M","DEMO-M","research")
        self.proposal()
        for role in ROLES:
            self.h.vote(role,"DEMO-P","approve")
        with self.assertRaises(sqlite3.IntegrityError):
            self.h.activate("operator","DEMO-P")
        self.assertEqual(self.h.db.execute("SELECT state FROM hrm_proposals").fetchone(),("held",))
        self.assertEqual(self.h.report("auditor")["members"],[])

if __name__ == "__main__":
    unittest.main()

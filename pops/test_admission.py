import unittest
from pops.admission import EXPOPS, COPI, GPTI, ATI


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.p = EXPOPS()
        self.p.register("demo-gec", "demo-role", COPI)

    def step(self, action, actor, evidence="demo-receipt"):
        return self.p.advance("demo-gec", action, actor, evidence)

    def test_no_invitation_without_coordination(self):
        with self.assertRaises(PermissionError):
            self.step("invite", COPI)
        self.step("coordinate", COPI)
        with self.assertRaises(PermissionError):
            self.step("invite", GPTI)

    def test_chair_final_only(self):
        for action, actor in [("coordinate", COPI), ("invite", COPI), ("accept", COPI), ("verify", GPTI)]:
            self.step(action, actor)
        with self.assertRaises(PermissionError):
            self.step("approve", GPTI)
        self.assertEqual(self.step("approve", ATI).status, "active")
        self.assertEqual(self.p.pending(), [])

    def test_no_early_approval(self):
        with self.assertRaises(PermissionError):
            self.step("approve", ATI)

    def test_pending_has_owner_and_next_action(self):
        for action, actor in [("coordinate", COPI), ("invite", COPI), ("accept", COPI), ("verify", GPTI)]:
            r = self.step(action, actor)
            self.assertTrue(r.owner and r.next_action)
            self.assertIn(r, self.p.pending())

    def test_human_block_and_resume(self):
        self.step("coordinate", COPI)
        r = self.step("human_block", GPTI)
        self.assertEqual(r.owner, ATI)
        with self.assertRaises(PermissionError):
            self.step("resolve", COPI)
        self.assertEqual(self.step("resolve", ATI).status, "coordinated")
        self.assertEqual(self.step("invite", COPI).status, "invited")

    def test_evidence_required(self):
        with self.assertRaises(ValueError):
            self.step("coordinate", COPI, "")
        self.assertEqual(self.p.records["demo-gec"].status, "registered")

    def test_duplicate_and_unapproved_intake(self):
        with self.assertRaises(ValueError):
            self.p.register("demo-gec", "another-role", COPI)
        with self.assertRaises(PermissionError):
            self.p.register("other-gec", "role", "unknown")


if __name__ == "__main__":
    unittest.main()

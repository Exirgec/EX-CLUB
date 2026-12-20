import unittest
import sqlite3
from crm.store import CRM
from crm.beauty_marketing import Marketing
from crm.social import Social
from guard.policy import Guard

class SocialTest(unittest.TestCase):
    def setUp(self):
        self.crm=CRM(":memory:")
        self.addCleanup(self.crm.close)
        self.guard=Guard({"writer":["marketing.DEMO-A.write","marketing.DEMO-A.read","guard.stop"],
                          "owner":["marketing.DEMO-A.review"],
                          "other":["marketing.DEMO-B.write","marketing.DEMO-B.read"]})
        self.m=Marketing(self.crm,self.guard,"DEMO-A")
        self.m.campaign("writer","DEMO-C","social")
        self.s=Social(self.m)
        self.s.draft("writer","DEMO-P","DEMO-C","instagram","quality")

    def test_samples(self):
        self.assertEqual(len(self.s.sample("writer","DEMO-C","instagram")),3)
    def test_approval_required(self):
        with self.assertRaises(ValueError): self.s.schedule("writer","DEMO-P",1,"2027-01-01T10:00+00:00")
    def test_author_cannot_approve(self):
        with self.assertRaises(PermissionError): self.s.review("writer","DEMO-P",1,True)
    def test_revision_and_stale_version(self):
        self.s.review("owner","DEMO-P",1,False)
        self.s.revise("writer","DEMO-P",1,"care")
        with self.assertRaises(ValueError): self.s.review("owner","DEMO-P",1,True)
        self.s.review("owner","DEMO-P",2,True)
        self.s.schedule("writer","DEMO-P",2,"2027-01-01T09:00-05:00")
        self.assertEqual(self.s.dashboard("writer","DEMO-C")["posts"][0]["planned_at"],"2027-01-01T14:00:00+00:00")
        with self.assertRaises(ValueError): self.s.schedule("writer","DEMO-P",2,"2027-01-01T09:00-05:00")
    def test_timezone_required(self):
        self.s.review("owner","DEMO-P",1,True)
        with self.assertRaises(ValueError): self.s.schedule("writer","DEMO-P",1,"2027-01-01T09:00")
    def test_tenant_isolation(self):
        b=Marketing(self.crm,self.guard,"DEMO-B")
        b.campaign("other","DEMO-C","social")
        s=Social(b)
        self.assertEqual(s.dashboard("other","DEMO-C")["posts"],[])
        with self.assertRaises(PermissionError): self.s.dashboard("other","DEMO-C")
    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError): self.s.draft("writer","DEMO-P","DEMO-C","instagram","care")
    def test_feedback_and_actions(self):
        for i,k in enumerate(["price","quality","price"]):
            self.s.feedback("writer","DEMO-F"+str(i),"DEMO-C",k)
        f=self.s.dashboard("writer","DEMO-C")["feedback"]
        self.assertEqual((f[0]["category"],f[0]["count"]),("price",2))
        with self.assertRaises(ValueError): self.s.feedback("writer","DEMO-F3","DEMO-C","real name")
    def test_real_id_and_wrong_campaign_rejected(self):
        with self.assertRaises(ValueError): self.s.draft("writer","real@example.com","DEMO-C","instagram","care")
        self.m.campaign("writer","DEMO-X","email")
        with self.assertRaises(ValueError): self.s.draft("writer","DEMO-Q","DEMO-X","instagram","care")
    def test_hold_and_stop(self):
        with self.assertRaises(PermissionError): self.s.publish()
        self.guard.stop("writer")
        with self.assertRaises(PermissionError): self.s.dashboard("writer","DEMO-C")

if __name__=="__main__":
    unittest.main()

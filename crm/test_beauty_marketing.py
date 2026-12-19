import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from crm.store import CRM
from crm.beauty_marketing import Marketing, ASSETS
from guard.policy import Guard
from m2m.board import Board
from box.store import Box
from pos.store import POS, seed

class MarketingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.crm = CRM(self.root/"crm.db")
        self.addCleanup(self.crm.close)
        self.pos = POS(self.root/"pos.db")
        self.addCleanup(self.pos.close)
        seed(self.pos)
        self.guard = Guard({"operator":["marketing.DEMO-A.read","marketing.DEMO-A.write","guard.stop"],
                            "other":["marketing.DEMO-B.read","marketing.DEMO-B.write"],
                            "viewer":["marketing.DEMO-A.read"]})
        self.a = Marketing(self.crm,self.guard,"DEMO-A")
        self.b = Marketing(self.crm,self.guard,"DEMO-B")
        self.a.campaign("operator","DEMO-C","google_ads",500)
        self.a.lead("operator","DEMO-L","DEMO-C")

    def qualify_book(self):
        self.assertTrue(self.a.qualify("operator","DEMO-L",True,True))
        self.a.book("operator","DEMO-L","DEMO-SLOT")

    def test_consent_default_deny_and_withdraw(self):
        with self.assertRaises(PermissionError):
            self.a.communication_preview("operator","DEMO-L","sms")
        self.a.consent("operator","DEMO-L","email",True)
        self.assertFalse(self.a.communication_preview("operator","DEMO-L","email")["transmitted"])
        with self.assertRaises(PermissionError):
            self.a.communication_preview("operator","DEMO-L","sms")
        self.a.consent("operator","DEMO-L","email",False)
        with self.assertRaises(PermissionError):
            self.a.communication_preview("operator","DEMO-L","email")

    def test_media_and_review_draft_only(self):
        for kind in ("photo","video","review_reply"):
            with self.assertRaises(PermissionError):
                self.a.asset_preview("operator",kind,"DEMO-ASSET","DEMO-L")
            with self.assertRaises(PermissionError):
                self.a.asset_preview("operator",kind,"DEMO-ASSET")
        self.a.consent("operator","DEMO-L","media",True)
        self.a.consent("operator","DEMO-L","review",True)
        for kind in ASSETS:
            self.assertFalse(self.a.asset_preview("operator",kind,"DEMO-ASSET","DEMO-L")["published"])
        self.a.consent("operator","DEMO-L","media",False)
        with self.assertRaises(PermissionError):
            self.a.asset_preview("operator","photo","DEMO-ASSET","DEMO-L")

    def test_duplicate_and_orphan_rollback(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.lead("operator","DEMO-L","DEMO-C")
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.lead("operator","DEMO-ORPHAN","DEMO-ABSENT")
        self.assertEqual(self.crm.db.execute("SELECT COUNT(*) FROM contacts").fetchone()[0],1)

    def test_qualification_and_duplicate_booking(self):
        self.assertFalse(self.a.qualify("operator","DEMO-L",True,False))
        with self.assertRaises(ValueError):
            self.a.book("operator","DEMO-L","DEMO-SLOT")
        self.qualify_book()
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.book("operator","DEMO-L","DEMO-SLOT2")
        self.a.lead("operator","DEMO-L2","DEMO-C")
        self.a.qualify("operator","DEMO-L2",True,True)
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.book("operator","DEMO-L2","DEMO-SLOT")

    def test_tenant_and_role_isolation(self):
        self.b.campaign("other","DEMO-C","local_seo")
        self.b.lead("other","DEMO-L","DEMO-C")
        self.b.lead("other","DEMO-B-ONLY","DEMO-C")
        with self.assertRaises(PermissionError):
            self.b.export("operator")
        with self.assertRaises(PermissionError):
            self.a.consent("viewer","DEMO-L","sms",True)
        self.assertNotIn("DEMO-B-ONLY",self.a.export("viewer"))
        with self.assertRaises(KeyError):
            self.a.consent("operator","DEMO-B-ONLY","sms",True)

    def test_real_pos_reconciliation_and_duplicate_attribution(self):
        self.qualify_book()
        self.pos.sell("DEMO-S","DEMO-A",{"DEMO-SOAP":2})
        self.a.attribute_sale("operator","DEMO-L",self.pos,"DEMO-S")
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.attribute_sale("operator","DEMO-L",self.pos,"DEMO-S")
        self.pos.refund("DEMO-R","DEMO-S",{"DEMO-SOAP":1})
        report = self.a.report("viewer","DEMO-C",self.pos)
        self.assertEqual(report["net_revenue_minor"],1000)
        self.assertEqual(report["net_revenue_minor"],self.pos.report("DEMO-A")["net_sales_minor"])
        self.assertEqual(report["cost_per_booking_minor"],500)
        self.assertEqual(report["roas"],2)
        self.pos.sell("DEMO-S2","DEMO-B",{"DEMO-SOAP":1})
        with self.assertRaises(ValueError):
            self.a.attribute_sale("operator","DEMO-L",self.pos,"DEMO-S2")

    def test_zero_denominators_and_invalid_inputs(self):
        self.a.campaign("operator","DEMO-Z","meta_ads")
        r = self.a.report("viewer","DEMO-Z",self.pos)
        self.assertIsNone(r["roas"])
        self.assertIsNone(r["cost_per_booking_minor"])
        for key in ("real@example.com","DEMO-person@example.com","DEMO-"):
            with self.assertRaises(ValueError):
                self.a.lead("operator",key,"DEMO-C")
        with self.assertRaises(ValueError):
            self.a.campaign("operator","DEMO-C2","google_ads",True)

    def test_export_delete_and_persistence(self):
        self.qualify_book()
        self.a.consent("operator","DEMO-L","email",True)
        other = CRM(self.root/"crm.db")
        self.addCleanup(other.close)
        reopened = Marketing(other,self.guard,"DEMO-A")
        self.assertEqual(json.loads(reopened.export("viewer"))["booking"][0][1],"DEMO-L")
        reopened.erase_lead("operator","DEMO-L")
        self.assertEqual(json.loads(self.a.export("viewer"))["lead"],[])
        self.assertEqual(json.loads(self.a.export("viewer"))["consent"],[])
        self.assertEqual(json.loads(self.a.export("viewer"))["booking"],[])
        self.assertEqual(self.crm.db.execute("SELECT COUNT(*) FROM contacts").fetchone()[0],0)

    def test_m2m_box_and_stop(self):
        board = Board(self.root/"board.db")
        box = Box(self.root/"box.db")
        self.addCleanup(board.close)
        self.addCleanup(box.close)
        key = self.a.plan_task("operator",board,"DEMO-T","website","DEMO-OWNER")
        self.assertTrue(board.start(key))
        receipt = box.put(key,self.a.asset_preview("operator","website","DEMO-ASSET"))
        self.assertEqual(box.get(key)["sha256"],receipt["sha256"])
        self.assertTrue(board.finish(key,receipt["sha256"]))
        self.guard.stop("operator")
        with self.assertRaises(PermissionError):
            self.a.asset_preview("operator","website","DEMO-ASSET")

if __name__ == "__main__":
    unittest.main()

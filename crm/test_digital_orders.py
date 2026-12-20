import json,sqlite3,tempfile,unittest
from pathlib import Path
from crm.store import CRM
from crm.beauty_marketing import Marketing
from crm.digital_orders import DigitalOrders
from guard.policy import Guard

class DigitalTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"crm.db"
        self.crm=CRM(self.path); self.addCleanup(self.crm.close)
        self.actor="DEMO-OP"
        self.guard=Guard({self.actor:["marketing.DEMO-A.write","marketing.DEMO-A.read",
                        "digital.DEMO-A.train","digital.DEMO-A.quality","guard.stop"],
                        "DEMO-VIEW":["marketing.DEMO-A.read"],
                        "DEMO-OTHER":["marketing.DEMO-B.write","marketing.DEMO-B.read"]})
        self.m=Marketing(self.crm,self.guard,"DEMO-A")
        self.m.campaign(self.actor,"DEMO-C","referral")
        self.m.lead(self.actor,"DEMO-L","DEMO-C")
        self.m.qualify(self.actor,"DEMO-L",True,True)
        self.d=DigitalOrders(self.m)
        self.d.create(self.actor,"DEMO-O","DEMO-L","DEMO-INPUT")
        self.d.train(self.actor,self.actor)
    def advance(self,n,action):
        return self.d.advance(self.actor,"DEMO-O","DEMO-E"+str(n),action,self.actor)
    def test_complete(self):
        for n,a,state in [(1,"prepare","prepared"),(2,"review","reviewed"),(3,"approve","approved"),(4,"deliver","delivered")]:
            self.assertEqual(self.advance(n,a)["state"],state)
        self.assertEqual(self.d.status(self.actor,"DEMO-O")["state"],"delivered")
    def test_no_skip(self):
        with self.assertRaises(ValueError):self.advance(1,"deliver")
        self.assertEqual(self.d.status(self.actor,"DEMO-O")["state"],"received")
    def test_rework(self):
        self.advance(1,"prepare");self.advance(2,"review")
        self.assertEqual(self.advance(3,"rework")["state"],"received")
        self.assertEqual(self.advance(4,"prepare")["state"],"prepared")
    def test_replay(self):
        self.advance(1,"prepare")
        self.assertTrue(self.advance(1,"prepare")["replayed"])
        with self.assertRaises(ValueError):self.advance(1,"review")
        self.assertEqual(len(json.loads(self.d.export(self.actor))["events"]),1)
    def test_training_and_actor(self):
        self.guard=Guard({"DEMO-NEW":["marketing.DEMO-A.write"]})
        self.m.guard=self.guard
        with self.assertRaises(PermissionError):
            self.d.advance("DEMO-NEW","DEMO-O","DEMO-E","prepare","DEMO-NEW")
        with self.assertRaises(PermissionError):
            self.d.advance("DEMO-NEW","DEMO-O","DEMO-E","prepare",self.actor)
    def test_quality_permission(self):
        self.advance(1,"prepare");self.advance(2,"review")
        self.m.guard=Guard({self.actor:["marketing.DEMO-A.write"]})
        with self.assertRaises(PermissionError): self.advance(3,"approve")
    def test_preferences_snapshot(self):
        self.d.preferences(self.actor,"DEMO-L",{"finish":"matte"})
        self.d.create(self.actor,"DEMO-P","DEMO-L","DEMO-I")
        self.d.preferences(self.actor,"DEMO-L",{"finish":"gloss"})
        self.assertEqual(self.d.status(self.actor,"DEMO-P")["preferences"],{"finish":"matte"})
        with self.assertRaises(ValueError):self.d.preferences(self.actor,"DEMO-L",{"medical":"anything"})
    def test_tenant_and_role(self):
        other=DigitalOrders(Marketing(self.crm,self.guard,"DEMO-B"))
        with self.assertRaises(PermissionError):other.export(self.actor)
        self.assertEqual(json.loads(other.export("DEMO-OTHER"))["orders"],[])
        with self.assertRaises(PermissionError):self.d.create("DEMO-VIEW","DEMO-V","DEMO-L","DEMO-I")
    def test_erase(self):
        self.advance(1,"prepare")
        self.m.erase_lead(self.actor,"DEMO-L")
        out=json.loads(self.d.export(self.actor))
        self.assertEqual(out["orders"],[]);self.assertEqual(out["events"],[])
    def test_persistence(self):
        self.advance(1,"prepare")
        crm=CRM(self.path);self.addCleanup(crm.close)
        other=DigitalOrders(Marketing(crm,self.guard,"DEMO-A"))
        self.assertEqual(other.status(self.actor,"DEMO-O")["state"],"prepared")
    def test_stop(self):
        self.guard.stop(self.actor)
        with self.assertRaises(PermissionError):self.advance(1,"prepare")
    def test_invalid_and_duplicate(self):
        with self.assertRaises(ValueError):self.d.create(self.actor,"real","DEMO-L","DEMO-I")
        with self.assertRaises(sqlite3.IntegrityError):self.d.create(self.actor,"DEMO-O","DEMO-L","DEMO-I")
        self.m.lead(self.actor,"DEMO-U","DEMO-C")
        with self.assertRaises(ValueError):self.d.create(self.actor,"DEMO-U","DEMO-U","DEMO-I")

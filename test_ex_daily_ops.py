import sqlite3
import tempfile
import unittest
from pathlib import Path
from ex_daily_ops import LocalOps
from ex_club import Conductor

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.tmp.name)/"private.sqlite")
        self.ops=LocalOps(self.path)
    def tearDown(self):
        self.ops.close()
        self.tmp.cleanup()
    def order(self,i,amount=6900,confirmed=True):
        return self.ops.execute(f"key{i}","record_confirmed_order",{"customer":"customer1","order":f"order{i}","cents":amount,"evidence":f"review{i}","operator_confirmed":confirmed})
    def test_reward_threshold(self):
        for i in range(6): out=self.order(i)
        self.assertEqual(out["mentor_sessions_earned"],1)
        self.assertEqual(self.order(5),out)
        self.assertEqual(self.order(6,100)["mentor_sessions_earned"],1)
    def test_external_payment_blocked(self):
        with self.assertRaises(ValueError): self.order(1,confirmed=False)
        self.assertFalse(self.order(1)["processor_called"])
    def test_conflict(self):
        self.order(1)
        with self.assertRaises(ValueError): self.order(1,100)
    def test_restart(self):
        self.order(1); self.ops.close(); self.ops=LocalOps(self.path)
        self.assertEqual(self.order(2)["eligible_orders"],2)
    def slot(self):
        return {"slot":"slot1","provider":"provider1","start":"2026-12-19T10:00:00-05:00","end":"2026-12-19T11:00:00-05:00"}
    def test_booking(self):
        self.ops.execute("s","create_slot",self.slot())
        data={"slot":"slot1","client":"client1"}
        self.assertEqual(self.ops.execute("b","book_slot",data)["status"],"BOOKED")
        with self.assertRaises(sqlite3.IntegrityError): self.ops.execute("x","book_slot",{"slot":"slot1","client":"other"})
        self.assertEqual(self.ops.execute("c","cancel_booking",data)["status"],"AVAILABLE")
        self.assertEqual(self.ops.execute("d","book_slot",{"slot":"slot1","client":"other"})["status"],"BOOKED")
    def test_overlap(self):
        self.ops.execute("s","create_slot",self.slot())
        with self.assertRaises(ValueError): self.ops.execute("t","create_slot",dict(self.slot(),slot="slot2"))
    def test_funding(self):
        r=self.ops.execute("f","funding_checklist",{"case":"case1","business":"biz1","documents":["business_profile"]})
        self.assertEqual(len(r["missing"]),4)
        self.assertIsNone(r["credit_decision"])
    def test_consent(self):
        with self.assertRaises(ValueError): self.ops.execute("l","lead_followup",{"lead":"lead1","owner":"owner1"})
        self.assertFalse(self.ops.execute("l","lead_followup",{"lead":"lead1","owner":"owner1","consent":True})["message_sent"])
    def test_conductor(self):
        c=Conductor()
        try:
            self.ops.register(c)
            r=c.conduct({"key":"lead","op":"lead_followup","data":{"lead":"lead1","owner":"owner1","consent":True}},["ex-daily-ops"])
            self.assertEqual(r["status"],"DONE")
        finally: c.close()
if __name__=="__main__": unittest.main()

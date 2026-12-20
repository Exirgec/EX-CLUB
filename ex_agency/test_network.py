import tempfile
import unittest
from pathlib import Path
from ex_agency.network import Network
from ex_m2m.board import Board

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.n=Network(self.path/"agency.db")
        self.n.add_member("a","market1",0,vetted=True)
        self.n.add_member("b","market2",5,vetted=True)
        self.n.add_member("c","market1",5,vetted=True)
        self.n.add_member("u","market3",5)
    def tearDown(self):
        self.n.close()
        self.tmp.cleanup()
    def test_circle(self):
        self.assertTrue(self.n.join_circle("circle","a"))
        self.assertFalse(self.n.join_circle("circle","a"))
        with self.assertRaises(ValueError): self.n.join_circle("circle","c")
        with self.assertRaises(ValueError): self.n.join_circle("circle","u")
    def test_max_nine(self):
        for i in range(10):
            self.n.add_member(f"m{i}",f"sector{i}",1,vetted=True)
        for i in range(9): self.n.join_circle("circle",f"m{i}")
        with self.assertRaises(ValueError): self.n.join_circle("circle","m9")
    def test_consent(self):
        with self.assertRaises(ValueError): self.n.propose("r","a","b",1)
        with self.assertRaises(ValueError): self.n.propose("r","a","u",1,consent=True)
    def test_duplicate(self):
        self.assertTrue(self.n.propose("r","a","b",4,consent=True))
        self.assertFalse(self.n.propose("r","a","b",4,consent=True))
        with self.assertRaises(ValueError): self.n.propose("r","a","b",1,consent=True)
    def test_recipient_and_capacity(self):
        self.n.propose("r","a","b",4,consent=True)
        with self.assertRaises(ValueError): self.n.decide("r","a",accept=True)
        self.assertTrue(self.n.decide("r","b",accept=True))
        self.assertFalse(self.n.decide("r","b",accept=True))
        self.assertEqual(self.n.member("b")[2],1)
        self.n.propose("r2","c","b",2,consent=True)
        with self.assertRaises(ValueError): self.n.decide("r2","b",accept=True)
        self.assertEqual(self.n.referral("r2")[3],"proposed")
    def test_decline(self):
        self.n.propose("r","a","b",4,consent=True)
        self.n.decide("r","b",accept=False)
        self.assertEqual(self.n.member("b")[2],5)
        with self.assertRaises(ValueError): self.n.decide("r","b",accept=True)
    def test_restart(self):
        self.n.propose("r","a","b",4,consent=True)
        self.n.decide("r","b",accept=True)
        self.n.close()
        self.n=Network(self.path/"agency.db")
        self.assertEqual(self.n.referral("r")[3],"accepted")
        self.assertEqual(self.n.member("b")[2],1)
    def test_m2m_actual_board(self):
        board=Board(self.path/"m2m.db",self.path)
        try:
            self.n.propose("r","a","b",2,consent=True)
            with self.assertRaises(ValueError): self.n.plan_m2m("r",board)
            self.n.decide("r","b",accept=True)
            result=self.n.plan_m2m("r",board)
            self.assertEqual(result["owner"],"b")
            self.assertEqual(result["status"],"ready")
            self.assertEqual(result,self.n.plan_m2m("r",board))
            self.assertEqual(len(board.snapshot()["missions"]),1)
        finally: board.close()
    def test_no_free_text(self):
        with self.assertRaises(ValueError): self.n.add_member("private@email.test","sector",1)
if __name__=="__main__": unittest.main()

import unittest
from hrm.store import HRM, ROLES, demo_guard
from hrm.payroll_preview import PayrollPreview

class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.h=HRM(":memory:",demo_guard())
        self.p=PayrollPreview(self.h)
        for name,kind,rate in [("DEMO-M","employee",3000),("DEMO-V","volunteer",0)]:
            key=name+"-P"
            self.h.propose("operator",key,name,kind,"research","gec",rate)
            for role in ROLES:self.h.vote(role,key,"approve")
            self.h.activate("operator",key)
        self.h.log_time("operator","DEMO-T","DEMO-M","2026-12-01",120)
    def tearDown(self):self.h.close()
    def preview(self):
        return self.p.preview("operator","DEMO-PAY","2026-12-01","2026-12-07")
    def test_calculation(self):
        self.p.leave("operator","DEMO-L","DEMO-M","2026-12-02",60,True)
        self.p.adjustment("operator","DEMO-B","DEMO-M","2026-12-02","bonus",1000)
        self.p.adjustment("operator","DEMO-D","DEMO-M","2026-12-02","fixture_deduction",2000)
        r=self.preview()
        self.assertEqual(len(r["records"]),1)
        self.assertEqual(r["records"][0]["net_fixture_cents"],8000)
        self.assertFalse(r["payment_executed"])
    def test_period(self):
        self.h.log_time("operator","DEMO-T2","DEMO-M","2026-12-08",60)
        self.assertEqual(self.preview()["records"][0]["worked_minutes"],120)
    def test_idempotency(self):
        args=("operator","DEMO-B","DEMO-M","2026-12-02","bonus",1)
        self.assertTrue(self.p.adjustment(*args)); self.assertFalse(self.p.adjustment(*args))
        with self.assertRaises(ValueError): self.p.adjustment(*args[:-1],2)
        self.assertEqual(self.preview(),self.preview())
    def test_permission(self):
        with self.assertRaises(PermissionError):self.p.preview("auditor","DEMO-PAY","2026-12-01","2026-12-07")
        with self.assertRaises(ValueError):self.p.adjustment("operator","DEMO-B","DEMO-V","2026-12-02","bonus",1)
    def test_payslip(self):
        self.preview()
        self.assertIn("NOT A LEGAL",self.p.payslip("auditor","DEMO-PAY","DEMO-M")["warning"])
    def test_excess(self):
        with self.assertRaises(ValueError):self.p.leave("operator","DEMO-L","DEMO-M","2026-12-01",1400,True)
    def test_deduction(self):
        self.p.adjustment("operator","DEMO-D","DEMO-M","2026-12-01","fixture_deduction",999999)
        with self.assertRaises(ValueError):self.preview()
    def test_snapshot(self):
        initial=self.preview()
        self.p.adjustment("operator","DEMO-B","DEMO-M","2026-12-02","bonus",1000)
        self.assertEqual(self.preview(),initial)

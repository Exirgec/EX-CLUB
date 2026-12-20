"""Independent synthetic HRM payroll preview. Never use for real payroll."""
import json
from datetime import date
from hrm.store import demo_id

KINDS = ("bonus", "commission", "overtime", "fixture_deduction")

def valid_day(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Invalid date")
    return value

class PayrollPreview:
    def __init__(self, hrm):
        self.hrm, self.db = hrm, hrm.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS hrm_pay_adjustments(
          id TEXT PRIMARY KEY, member TEXT NOT NULL REFERENCES hrm_members(id),
          day TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS hrm_leave_preview(
          id TEXT PRIMARY KEY, member TEXT NOT NULL REFERENCES hrm_members(id),
          day TEXT NOT NULL, minutes INTEGER NOT NULL, paid INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS hrm_pay_previews(
          id TEXT PRIMARY KEY, start TEXT NOT NULL, end TEXT NOT NULL,
          snapshot TEXT NOT NULL);
        """)
    def _write(self, actor, table, key, member, day, a, b):
        self.hrm.guard.require(actor, "hrm.time")
        demo_id(key); demo_id(member); valid_day(day)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT p.kind FROM hrm_members m JOIN hrm_proposals p ON p.id=m.proposal WHERE m.id=?", (member,)).fetchone()
            if not row or row[0] not in ("employee", "contractor"):
                raise ValueError("Paid synthetic member required")
            values = (member, day, a, b)
            old = self.db.execute(f"SELECT * FROM {table} WHERE id=?", (key,)).fetchone()
            if old:
                if old[1:] != values:
                    raise ValueError("Idempotency conflict")
                return False
            if table == "hrm_leave_preview":
                used = self.db.execute("SELECT COALESCE(SUM(minutes),0) FROM hrm_leave_preview WHERE member=? AND day=?", (member,day)).fetchone()[0]
                worked = self.db.execute("SELECT COALESCE(SUM(minutes),0) FROM hrm_time WHERE member=? AND day=?", (member,day)).fetchone()[0]
                if used + worked + a > 1440:
                    raise ValueError("Daily time limit")
            self.db.execute(f"INSERT INTO {table} VALUES(?,?,?,?,?)", (key,*values))
            self.hrm._audit("synthetic_payroll_input", key, actor, table)
        return True
    def adjustment(self, actor, key, member, day, kind, cents):
        if kind not in KINDS or type(cents) is not int or not 0 <= cents <= 100000000:
            raise ValueError("Invalid synthetic adjustment")
        return self._write(actor,"hrm_pay_adjustments",key,member,day,kind,cents)
    def leave(self, actor, key, member, day, minutes, paid):
        if type(minutes) is not int or not 1 <= minutes <= 1440 or type(paid) is not bool:
            raise ValueError("Invalid synthetic leave")
        return self._write(actor,"hrm_leave_preview",key,member,day,minutes,int(paid))
    def preview(self, actor, key, start, end):
        self.hrm.guard.require(actor,"hrm.execute")
        demo_id(key); valid_day(start); valid_day(end)
        if start > end:
            raise ValueError("Invalid period")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT start,end,snapshot FROM hrm_pay_previews WHERE id=?", (key,)).fetchone()
            if old:
                if old[:2] != (start,end):
                    raise ValueError("Idempotency conflict")
                return json.loads(old[2])
            records = []
            for member, kind, rate in self.db.execute("SELECT m.id,p.kind,p.rate FROM hrm_members m JOIN hrm_proposals p ON p.id=m.proposal ORDER BY m.id"):
                if kind not in ("employee","contractor"):
                    continue
                minutes = self.db.execute("SELECT COALESCE(SUM(minutes),0) FROM hrm_time WHERE member=? AND day BETWEEN ? AND ?",(member,start,end)).fetchone()[0]
                paid_leave = self.db.execute("SELECT COALESCE(SUM(minutes),0) FROM hrm_leave_preview WHERE member=? AND paid=1 AND day BETWEEN ? AND ?",(member,start,end)).fetchone()[0]
                unpaid = self.db.execute("SELECT COALESCE(SUM(minutes),0) FROM hrm_leave_preview WHERE member=? AND paid=0 AND day BETWEEN ? AND ?",(member,start,end)).fetchone()[0]
                excess = self.db.execute("""SELECT 1 FROM (SELECT day,SUM(minutes) total FROM (
                   SELECT day,minutes FROM hrm_time WHERE member=? AND day BETWEEN ? AND ?
                   UNION ALL SELECT day,minutes FROM hrm_leave_preview WHERE member=? AND day BETWEEN ? AND ?
                   ) GROUP BY day) WHERE total>1440 LIMIT 1""",(member,start,end,member,start,end)).fetchone()
                if excess:
                    raise ValueError("Combined daily time exceeds 24h")
                adj = dict(self.db.execute("SELECT kind,SUM(cents) FROM hrm_pay_adjustments WHERE member=? AND day BETWEEN ? AND ? GROUP BY kind",(member,start,end)))
                gross = (rate*(minutes+paid_leave)+30)//60 + sum(adj.get(k,0) for k in KINDS if k!="fixture_deduction")
                deduction = adj.get("fixture_deduction",0)
                if deduction > gross:
                    raise ValueError("Fixture deduction exceeds gross")
                records.append(dict(member=member,kind=kind,worked_minutes=minutes,paid_leave_minutes=paid_leave,unpaid_leave_minutes=unpaid,gross_estimate_cents=gross,fixture_deduction_cents=deduction,net_fixture_cents=gross-deduction,adjustments=adj))
            result = dict(mode="SYNTHETIC_ONLY",status="PREVIEW_NOT_PAYABLE",currency="CAD",period=[start,end],records=records,legal_tax_calculation=False,payment_executed=False,filing_executed=False)
            self.db.execute("INSERT INTO hrm_pay_previews VALUES(?,?,?,?)",(key,start,end,json.dumps(result,sort_keys=True)))
            self.hrm._audit("synthetic_payroll_preview",key,actor)
        return result
    def payslip(self, actor, key, member):
        self.hrm.guard.require(actor,"hrm.read")
        demo_id(key); demo_id(member)
        row = self.db.execute("SELECT snapshot FROM hrm_pay_previews WHERE id=?",(key,)).fetchone()
        if not row:
            raise KeyError(key)
        preview = json.loads(row[0])
        for rec in preview["records"]:
            if rec["member"] == member:
                return dict(warning="SYNTHETIC ONLY — NOT A LEGAL PAYSLIP",period=preview["period"],currency="CAD",**rec)
        raise KeyError(member)

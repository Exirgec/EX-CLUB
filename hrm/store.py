"""EX HRM: local synthetic-only extension of existing business staff records."""
import json
import re
from datetime import date
from business.operations import Operations
from guard.policy import Guard

ROLES = ("chair", "ceo", "vice-chair", "product")
KINDS = ("employee", "contractor", "volunteer", "agent")
SKILLS = ("research", "engineering", "design", "operations", "audit", "media", "support")
CLUBS = ("pop", "gec", "visionary")
ID = re.compile(r"DEMO-[A-Z0-9-]{1,40}\Z")


def demo_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Only synthetic DEMO identifiers accepted")
    return value


def demo_guard():
    return Guard({"operator": {"hrm.propose", "hrm.execute", "hrm.time", "hrm.read"},
                  "auditor": {"hrm.read"},
                  **{r: {"hrm.vote"} for r in ROLES}})


class HRM:
    """Trusted local operator only; no authentication or real payroll."""
    def __init__(self, path, guard):
        self.ops = Operations(path)
        self.db = self.ops.db
        self.guard = guard
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS hrm_proposals(
          id TEXT PRIMARY KEY, member TEXT NOT NULL, kind TEXT NOT NULL,
          skill TEXT NOT NULL, club TEXT NOT NULL, rate INTEGER NOT NULL,
          state TEXT NOT NULL DEFAULT 'held');
        CREATE TABLE IF NOT EXISTS hrm_votes(
          proposal TEXT REFERENCES hrm_proposals(id), role TEXT,
          decision TEXT NOT NULL, PRIMARY KEY(proposal, role));
        CREATE TABLE IF NOT EXISTS hrm_members(
          id TEXT PRIMARY KEY REFERENCES staff(id), proposal TEXT UNIQUE
          REFERENCES hrm_proposals(id));
        CREATE TABLE IF NOT EXISTS hrm_time(
          id TEXT PRIMARY KEY, member TEXT REFERENCES hrm_members(id),
          day TEXT NOT NULL, minutes INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS hrm_audit(
          seq INTEGER PRIMARY KEY, event TEXT NOT NULL, object TEXT NOT NULL,
          actor TEXT NOT NULL, detail TEXT NOT NULL);
        """)

    def close(self):
        self.ops.close()

    def _audit(self, event, obj, actor, detail=""):
        self.db.execute("INSERT INTO hrm_audit(event,object,actor,detail) VALUES(?,?,?,?)",
                        (event, obj, actor, detail))

    def propose(self, actor, key, member, kind, skill, club, rate_minor=0):
        self.guard.require(actor, "hrm.propose")
        demo_id(key)
        demo_id(member)
        if kind not in KINDS or skill not in SKILLS or club not in CLUBS:
            raise ValueError("Unknown synthetic classification")
        if type(rate_minor) is not int or not 0 <= rate_minor <= 1000000:
            raise ValueError("Invalid hourly estimate")
        if kind in ("volunteer", "agent") and rate_minor:
            raise ValueError("No wage estimate for this category")
        values = (member, kind, skill, club, rate_minor)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT member,kind,skill,club,rate FROM hrm_proposals WHERE id=?", (key,)).fetchone()
            if old is not None:
                if old != values:
                    raise ValueError("Idempotency conflict")
                return False
            self.db.execute("INSERT INTO hrm_proposals(id,member,kind,skill,club,rate) VALUES(?,?,?,?,?,?)", (key, *values))
            self._audit("proposed", key, actor)
        return True

    def vote(self, actor, key, decision):
        self.guard.require(actor, "hrm.vote")
        if actor not in ROLES or decision not in ("approve", "veto"):
            raise ValueError("Invalid vote")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state = self.db.execute("SELECT state FROM hrm_proposals WHERE id=?", (key,)).fetchone()
            if state != ("held",):
                raise ValueError("Proposal not held")
            old = self.db.execute("SELECT decision FROM hrm_votes WHERE proposal=? AND role=?", (key, actor)).fetchone()
            if old:
                if old != (decision,):
                    raise ValueError("Vote already recorded")
                return False
            self.db.execute("INSERT INTO hrm_votes VALUES(?,?,?)", (key, actor, decision))
            if decision == "veto":
                self.db.execute("UPDATE hrm_proposals SET state='rejected' WHERE id=?", (key,))
            self._audit(decision, key, actor)
        return True

    def activate(self, actor, key):
        self.guard.require(actor, "hrm.execute")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT member,skill,state FROM hrm_proposals WHERE id=?", (key,)).fetchone()
            if not row:
                raise KeyError(key)
            member, skill, state = row
            if state == "active":
                return False
            approvals = {r[0] for r in self.db.execute("SELECT role FROM hrm_votes WHERE proposal=? AND decision='approve'", (key,))}
            if state != "held" or approvals != set(ROLES):
                raise PermissionError("Four independent synthetic approvals required; veto blocks activation")
            # Extend the existing Operations staff table, atomically.
            self.db.execute("INSERT INTO staff VALUES(?,?,?)", (member, member, skill))
            self.db.execute("INSERT INTO hrm_members VALUES(?,?)", (member, key))
            self.db.execute("UPDATE hrm_proposals SET state='active' WHERE id=?", (key,))
            self._audit("activated", key, actor)
        return True

    def log_time(self, actor, key, member, day, minutes):
        self.guard.require(actor, "hrm.time")
        demo_id(key)
        demo_id(member)
        if date.fromisoformat(day).isoformat() != day or type(minutes) is not int or not 1 <= minutes <= 1440:
            raise ValueError("Invalid time")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT member,day,minutes FROM hrm_time WHERE id=?", (key,)).fetchone()
            if old:
                if old != (member, day, minutes):
                    raise ValueError("Idempotency conflict")
                return False
            total = self.db.execute("SELECT COALESCE(SUM(minutes),0) FROM hrm_time WHERE member=? AND day=?", (member, day)).fetchone()[0]
            if total + minutes > 1440:
                raise ValueError("Daily minutes exceed 24 hours")
            self.db.execute("INSERT INTO hrm_time VALUES(?,?,?,?)", (key, member, day, minutes))
            self._audit("time_logged", key, actor)
        return True

    def report(self, actor):
        self.guard.require(actor, "hrm.read")
        records = []
        for member, kind, skill, club, rate, minutes in self.db.execute("""
            SELECT m.id,p.kind,p.skill,p.club,p.rate,COALESCE(SUM(t.minutes),0)
            FROM hrm_members m JOIN hrm_proposals p ON p.id=m.proposal
            LEFT JOIN hrm_time t ON t.member=m.id GROUP BY m.id ORDER BY m.id
        """):
            records.append(dict(member=member, kind=kind, skill=skill, club=club,
                                minutes=minutes, gross_estimate_cents=(rate*minutes+30)//60))
        return {"mode": "SYNTHETIC_ONLY", "currency": "CAD", "members": records,
                "audit_events": self.db.execute("SELECT COUNT(*) FROM hrm_audit").fetchone()[0],
                "payment_executed": False}


def demo():
    hrm = HRM(":memory:", demo_guard())
    try:
        for n, kind, skill, club, rate in (
            (1, "employee", "research", "gec", 3000),
            (2, "contractor", "engineering", "visionary", 5000),
            (3, "volunteer", "support", "pop", 0),
            (4, "agent", "audit", "gec", 0),
        ):
            key, member = f"DEMO-P{n}", f"DEMO-M{n}"
            hrm.propose("operator", key, member, kind, skill, club, rate)
            for role in ROLES:
                hrm.vote(role, key, "approve")
            hrm.activate("operator", key)
            hrm.log_time("operator", f"DEMO-T{n}", member, "2026-12-17", 120)
        return hrm.report("auditor")
    finally:
        hrm.close()


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))

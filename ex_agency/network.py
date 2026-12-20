"""Local-only synthetic agency collaboration candidate; trusted operator, no outbound calls."""
import re
import sqlite3
from contextlib import contextmanager

def key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("Opaque identifier required")
    return value

class Network:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS agency_members(id TEXT PRIMARY KEY, market TEXT NOT NULL,
            vetted INTEGER NOT NULL CHECK(vetted IN (0,1)), capacity INTEGER NOT NULL CHECK(capacity>=0));
        CREATE TABLE IF NOT EXISTS agency_circles(circle TEXT, member TEXT REFERENCES agency_members(id),
            PRIMARY KEY(circle,member));
        CREATE TABLE IF NOT EXISTS agency_referrals(id TEXT PRIMARY KEY, source TEXT REFERENCES agency_members(id),
            target TEXT REFERENCES agency_members(id), units INTEGER CHECK(units>0), state TEXT CHECK(state IN ('proposed','accepted','declined')));
        CREATE TABLE IF NOT EXISTS agency_audit(seq INTEGER PRIMARY KEY, entity TEXT, event TEXT);
        """)
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
    def log(self, entity, event):
        self.db.execute("INSERT INTO agency_audit(entity,event) VALUES(?,?)", (entity,event))
    def member(self, id):
        row=self.db.execute("SELECT market,vetted,capacity FROM agency_members WHERE id=?", (key(id),)).fetchone()
        if not row: raise ValueError("Unknown member")
        return row
    def add_member(self, id, market, capacity, *, vetted=False):
        id,market=key(id),key(market)
        if type(capacity) is not int or capacity<0 or type(vetted) is not bool:
            raise ValueError("Invalid capacity or vetting")
        with self.tx():
            self.db.execute("INSERT INTO agency_members VALUES(?,?,?,?)",(id,market,int(vetted),capacity))
            self.log(id,"member-added")
    def join_circle(self, circle, member):
        circle,member=key(circle),key(member)
        with self.tx():
            market,vetted,_=self.member(member)
            if not vetted: raise ValueError("Vetting required")
            rows=self.db.execute("""SELECT c.member,m.market FROM agency_circles c
                JOIN agency_members m ON c.member=m.id WHERE c.circle=?""",(circle,)).fetchall()
            if any(r[0]==member for r in rows): return False
            if len(rows)>=9 or any(r[1]==market for r in rows):
                raise ValueError("Circle full or overlapping market")
            self.db.execute("INSERT INTO agency_circles VALUES(?,?)",(circle,member))
            self.log(circle,"member-joined")
            return True
    def propose(self, id, source, target, units, *, consent=False):
        id,source,target=key(id),key(source),key(target)
        if source==target or type(units) is not int or units<=0 or consent is not True:
            raise ValueError("Separate members, positive capacity and consent required")
        with self.tx():
            if not self.member(source)[1] or not self.member(target)[1]:
                raise ValueError("Vetting required")
            old=self.db.execute("SELECT source,target,units FROM agency_referrals WHERE id=?",(id,)).fetchone()
            if old:
                if old!=(source,target,units): raise ValueError("Idempotency conflict")
                return False
            self.db.execute("INSERT INTO agency_referrals VALUES(?,?,?,?,'proposed')",(id,source,target,units))
            self.log(id,"proposed")
            return True
    def decide(self, id, actor, *, accept):
        id,actor=key(id),key(actor)
        if type(accept) is not bool: raise ValueError("Boolean decision required")
        with self.tx():
            source,target,units,state=self.referral(id)
            if actor!=target or not self.member(actor)[1]: raise ValueError("Recipient decision required")
            desired="accepted" if accept else "declined"
            if state==desired: return False
            if state!="proposed": raise ValueError("Decision final")
            if accept:
                n=self.db.execute("UPDATE agency_members SET capacity=capacity-? WHERE id=? AND capacity>=?",
                                  (units,target,units)).rowcount
                if n!=1: raise ValueError("Insufficient available capacity")
            self.db.execute("UPDATE agency_referrals SET state=? WHERE id=?",(desired,id))
            self.log(id,desired)
            return True
    def referral(self,id):
        row=self.db.execute("SELECT source,target,units,state FROM agency_referrals WHERE id=?",(key(id),)).fetchone()
        if not row: raise ValueError("Unknown referral")
        return row
    def plan_m2m(self, id, board):
        """Idempotent local plan only; no dispatch, payment or production approval."""
        _,target,_,state=self.referral(id)
        if state!="accepted": raise ValueError("Accepted referral required")
        return board.create(project="EX-AGENCY",job=key(id),title="Review agreed collaboration",owner=target)
    def close(self):
        self.db.close()

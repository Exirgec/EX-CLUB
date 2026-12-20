"""Local, single-operator EX CLUB operations; no external side effects.
SQLite persists actual local work. Never put the database in a public repository.
No payment processing, lender submission, tax advice, or external messages.
"""
import argparse
import json
import re
import sqlite3
from datetime import datetime, timezone

def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("Use a pseudonymous identifier")
    return value

def cents(value):
    if type(value) is not int or not 0 <= value <= 100_000_000_00:
        raise ValueError("Use integer cents")
    return value

def when(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError("Timezone required")
    return t.astimezone(timezone.utc).isoformat()

class LocalOps:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS ex_ops_receipts(
          key TEXT PRIMARY KEY, op TEXT NOT NULL, input TEXT NOT NULL, output TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ex_ops_orders(
          id TEXT PRIMARY KEY, customer TEXT NOT NULL, cents INTEGER NOT NULL, evidence TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ex_ops_slots(id TEXT PRIMARY KEY, provider TEXT, start TEXT, end TEXT,
          UNIQUE(provider,start,end));
        CREATE TABLE IF NOT EXISTS ex_ops_bookings(slot TEXT PRIMARY KEY, client TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ex_ops_funding(id TEXT PRIMARY KEY, business TEXT NOT NULL, docs TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ex_ops_leads(id TEXT PRIMARY KEY, owner TEXT, consent INTEGER, status TEXT);
        """)
    def close(self):
        self.db.close()
    def execute(self, key, op, data):
        ident(key)
        canonical = json.dumps(data, sort_keys=True)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT op,input,output FROM ex_ops_receipts WHERE key=?", (key,)).fetchone()
            if old:
                if old[:2] != (op, canonical):
                    raise ValueError("Idempotency conflict")
                return json.loads(old[2])
            if op == "record_confirmed_order":
                customer = ident(data["customer"]); order = ident(data["order"])
                evidence = ident(data["evidence"]); total = cents(data["cents"])
                if data.get("operator_confirmed") is not True:
                    raise ValueError("External settlement evidence must be reviewed locally")
                self.db.execute("INSERT INTO ex_ops_orders VALUES(?,?,?,?)", (order,customer,total,evidence))
                eligible = self.db.execute("SELECT COUNT(*) FROM ex_ops_orders WHERE customer=? AND cents=6900",(customer,)).fetchone()[0]
                result = {"order":order,"recorded":True,"processor_called":False,
                          "eligible_orders":eligible,"mentor_sessions_earned":eligible//6,
                          "next_reward_orders":6-eligible%6,"reward_redemption":"HOLD_POLICY"}
            elif op == "create_slot":
                slot, provider = ident(data["slot"]), ident(data["provider"])
                start,end = when(data["start"]),when(data["end"])
                if start >= end:
                    raise ValueError("Invalid time range")
                if self.db.execute("SELECT 1 FROM ex_ops_slots WHERE provider=? AND start<? AND end>?",(provider,end,start)).fetchone():
                    raise ValueError("Overlapping provider slot")
                self.db.execute("INSERT INTO ex_ops_slots VALUES(?,?,?,?)",(slot,provider,start,end))
                result={"slot":slot,"status":"AVAILABLE"}
            elif op == "book_slot":
                slot,client=ident(data["slot"]),ident(data["client"])
                if not self.db.execute("SELECT 1 FROM ex_ops_slots WHERE id=?",(slot,)).fetchone():
                    raise ValueError("Unknown slot")
                # One reservation per slot, enforced atomically by a unique key.
                self.db.execute("INSERT INTO ex_ops_bookings VALUES(?,?)",(slot,client))
                result={"slot":slot,"status":"BOOKED","notification_sent":False}
            elif op == "cancel_booking":
                slot,client=ident(data["slot"]),ident(data["client"])
                if self.db.execute("DELETE FROM ex_ops_bookings WHERE slot=? AND client=?",(slot,client)).rowcount!=1:
                    raise ValueError("No matching reservation")
                result={"slot":slot,"status":"AVAILABLE"}
            elif op == "funding_checklist":
                case,business=ident(data["case"]),ident(data["business"])
                required=("business_profile","revenue_records","cashflow_forecast","funding_purpose","repayment_plan")
                docs=data["documents"]
                if not isinstance(docs,list) or any(x not in required for x in docs):
                    raise ValueError("Invalid checklist items")
                self.db.execute("INSERT INTO ex_ops_funding VALUES(?,?,?)",(case,business,json.dumps(sorted(set(docs)))))
                missing=[d for d in required if d not in docs]
                result={"case":case,"missing":missing,"status":"DOCUMENTS_READY" if not missing else "INCOMPLETE",
                        "credit_decision":None,"application_sent":False}
            elif op == "lead_followup":
                lead,owner=ident(data["lead"]),ident(data["owner"])
                if data.get("consent") is not True:
                    raise ValueError("Consent required")
                self.db.execute("INSERT INTO ex_ops_leads VALUES(?,?,1,'PENDING')",(lead,owner))
                result={"lead":lead,"owner":owner,"task":"Review and follow up","status":"PENDING","message_sent":False}
            else:
                raise ValueError("Unknown operation")
            self.db.execute("INSERT INTO ex_ops_receipts VALUES(?,?,?,?)",(key,op,canonical,json.dumps(result,sort_keys=True)))
            return result
    def register(self, conductor):
        conductor.register("ex-daily-ops", lambda task:self.execute(task["key"],task["op"],task["data"]))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,help="Private SQLite path outside repository")
    parser.add_argument("--key",required=True)
    parser.add_argument("--op",required=True)
    parser.add_argument("--data",required=True,help="JSON object with pseudonymous IDs")
    args=parser.parse_args()
    ops=LocalOps(args.db)
    try: print(json.dumps(ops.execute(args.key,args.op,json.loads(args.data)),ensure_ascii=False))
    finally: ops.close()
if __name__=="__main__": main()

"""EX CRM/EX AUTOMATE candidate. Offline non-clinical synthetic orders only."""
import json
from crm.beauty_marketing import demo, MODE

STEPS = {
    ("received", "prepare"): "prepared",
    ("prepared", "review"): "reviewed",
    ("reviewed", "approve"): "approved",
    ("reviewed", "rework"): "received",
    ("approved", "deliver"): "delivered",
}
PREFERENCES = {"finish": {"matte", "gloss"}, "size": {"small", "medium", "large"}}

class DigitalOrders:
    def __init__(self, marketing):
        self.marketing = marketing
        self.db = marketing.db
        self.tenant = marketing.tenant
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS digital_training(
          tenant TEXT, operator TEXT, PRIMARY KEY(tenant,operator));
        CREATE TABLE IF NOT EXISTS digital_preferences(
          tenant TEXT, lead TEXT, preferences TEXT NOT NULL,
          PRIMARY KEY(tenant,lead),
          FOREIGN KEY(tenant,lead) REFERENCES marketing_lead(tenant,id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS digital_orders(
          tenant TEXT, id TEXT, lead TEXT NOT NULL, state TEXT NOT NULL,
          preference_snapshot TEXT NOT NULL, input_ref TEXT NOT NULL,
          PRIMARY KEY(tenant,id),
          FOREIGN KEY(tenant,lead) REFERENCES marketing_lead(tenant,id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS digital_events(
          tenant TEXT, id TEXT, order_id TEXT NOT NULL, action TEXT NOT NULL,
          before_state TEXT NOT NULL, after_state TEXT NOT NULL, operator TEXT NOT NULL,
          PRIMARY KEY(tenant,id),
          FOREIGN KEY(tenant,order_id) REFERENCES digital_orders(tenant,id) ON DELETE CASCADE);
        """)

    def _require(self, actor, permission="write"):
        self.marketing._require(actor, permission)

    def train(self, actor, operator):
        self.marketing.guard.require(actor, "digital."+self.tenant+".train")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO digital_training VALUES(?,?)",
                            (self.tenant,demo(operator)))

    def preferences(self, actor, lead, prefs):
        self._require(actor)
        self.marketing._lead(lead)
        if not isinstance(prefs, dict) or any(k not in PREFERENCES or
                not isinstance(v,str) or v not in PREFERENCES[k] for k,v in prefs.items()):
            raise ValueError("Only enumerated non-clinical synthetic preferences")
        with self.db:
            self.db.execute("""INSERT INTO digital_preferences VALUES(?,?,?)
              ON CONFLICT(tenant,lead) DO UPDATE SET preferences=excluded.preferences""",
              (self.tenant,lead,json.dumps(prefs,sort_keys=True)))

    def create(self, actor, order, lead, input_ref):
        self._require(actor)
        self._require(actor,"read")
        order, lead, input_ref = map(demo,(order,lead,input_ref))
        if not self.marketing._lead(lead)[2]:
            raise ValueError("Qualified synthetic CRM lead required")
        with self.db:
            prefs = self.db.execute("SELECT preferences FROM digital_preferences WHERE tenant=? AND lead=?",
                                    (self.tenant,lead)).fetchone()
            snapshot = prefs[0] if prefs else "{}"
            self.db.execute("INSERT INTO digital_orders VALUES(?,?,?,?,?,?)",
                            (self.tenant,order,lead,"received",snapshot,input_ref))
        return self.status(actor,order)

    def status(self, actor, order):
        self._require(actor,"read")
        row = self.db.execute("SELECT lead,state,preference_snapshot,input_ref FROM digital_orders WHERE tenant=? AND id=?",
                              (self.tenant,demo(order))).fetchone()
        if row is None: raise KeyError(order)
        return dict(mode=MODE,order=order,lead=row[0],state=row[1],
                    preferences=json.loads(row[2]),input_ref=row[3])

    def advance(self, actor, order, event, action, operator):
        self._require(actor)
        order,event,operator=map(demo,(order,event,operator))
        if actor != operator:
            raise PermissionError("Trusted host actor and operator must match")
        if action not in {a for _,a in STEPS}:
            raise ValueError("Unknown action")
        if action in {"approve","rework"}:
            self.marketing.guard.require(actor,"digital."+self.tenant+".quality")
        # Lock mutations across local SQLite connections before reading the state.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if not self.db.execute("SELECT 1 FROM digital_training WHERE tenant=? AND operator=?",
                                   (self.tenant,operator)).fetchone():
                raise PermissionError("Training required")
            prior=self.db.execute("SELECT order_id,action,operator,after_state FROM digital_events WHERE tenant=? AND id=?",
                                  (self.tenant,event)).fetchone()
            if prior:
                if prior[:3] != (order,action,operator): raise ValueError("Conflicting event replay")
                self.db.commit()
                return dict(mode=MODE,state=prior[3],replayed=True)
            row=self.db.execute("SELECT state FROM digital_orders WHERE tenant=? AND id=?",
                                (self.tenant,order)).fetchone()
            if not row: raise KeyError(order)
            before=row[0]
            after=STEPS.get((before,action))
            if not after: raise ValueError("Invalid stage transition")
            self.db.execute("UPDATE digital_orders SET state=? WHERE tenant=? AND id=?",
                            (after,self.tenant,order))
            self.db.execute("INSERT INTO digital_events VALUES(?,?,?,?,?,?,?)",
                            (self.tenant,event,order,action,before,after,operator))
            self.db.commit()
            return dict(mode=MODE,state=after,replayed=False)
        except BaseException:
            self.db.rollback()
            raise

    def export(self,actor):
        self._require(actor,"read")
        return json.dumps(dict(mode=MODE,tenant=self.tenant,**{
            table:self.db.execute("SELECT * FROM digital_"+table+" WHERE tenant=? ORDER BY 2",
                                  (self.tenant,)).fetchall()
            for table in ("orders","events","preferences","training")}),sort_keys=True)

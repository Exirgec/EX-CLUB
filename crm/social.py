"""EX SOCIAL — offline, synthetic-only extension of EX CRM/PR (MIT)."""
import json
from datetime import datetime, timezone
from crm.beauty_marketing import demo, MODE

CHANNELS = ("instagram", "facebook", "linkedin", "youtube", "tiktok", "x")
TOPICS = {
    "quality": "What should customers look for in a quality service?",
    "care": "Three ways to care for your purchase after delivery.",
    "feedback": "What could we improve? Tell us what matters to you.",
}
ACTIONS = {"price": "Clarify pricing", "quality": "Review quality process",
           "service": "Improve service workflow", "access": "Improve accessibility"}

class Social:
    """Uses existing Marketing authorization, campaign and SQLite store.
    No network operations; scheduling is a local plan, never a publish command.
    """
    def __init__(self, marketing):
        self.m = marketing
        self.db = marketing.db
        self.tenant = marketing.tenant
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS social_post(
            tenant TEXT, id TEXT, campaign TEXT NOT NULL, channel TEXT NOT NULL,
            topic TEXT NOT NULL, version INTEGER NOT NULL, state TEXT NOT NULL,
            planned_at TEXT, PRIMARY KEY(tenant,id),
            FOREIGN KEY(tenant,campaign) REFERENCES marketing_campaign(tenant,id));
        CREATE TABLE IF NOT EXISTS social_feedback(
            tenant TEXT, id TEXT, campaign TEXT NOT NULL, category TEXT NOT NULL,
            PRIMARY KEY(tenant,id),
            FOREIGN KEY(tenant,campaign) REFERENCES marketing_campaign(tenant,id));
        """)

    def _auth(self, actor, role="write"):
        self.m._require(actor, role)

    def _campaign(self, key):
        if self.db.execute("SELECT channel FROM marketing_campaign WHERE tenant=? AND id=?",
                           (self.tenant, demo(key))).fetchone() != ("social",):
            raise ValueError("Existing same-tenant social campaign required")

    def draft(self, actor, key, campaign, channel, topic):
        self._auth(actor)
        self._campaign(campaign)
        if channel not in CHANNELS or topic not in TOPICS:
            raise ValueError("Unknown channel/topic")
        with self.db:
            self.db.execute("INSERT INTO social_post VALUES(?,?,?,?,?,1,'draft',NULL)",
                            (self.tenant, demo(key), campaign, channel, topic))

    def sample(self, actor, campaign, channel):
        self._auth(actor)
        self._campaign(campaign)
        if channel not in CHANNELS:
            raise ValueError("Unknown channel")
        return [{"topic": k, "caption": v, "channel": channel,
                 "mode": MODE} for k, v in TOPICS.items()]

    def _change(self, actor, key, version, before, sql, args, role="write"):
        self._auth(actor, role)
        if type(version) is not int or version < 1:
            raise ValueError("Expected version required")
        with self.db:
            cur = self.db.execute(
                "UPDATE social_post SET "+sql+" WHERE tenant=? AND id=? AND version=? AND state=?",
                (*args, self.tenant, demo(key), version, before))
            if cur.rowcount != 1:
                raise ValueError("Stale version or invalid state")

    def review(self, actor, key, version, approve):
        if type(approve) is not bool:
            raise ValueError("Explicit decision required")
        self._change(actor,key,version,"draft","state=?",("approved" if approve else "changes",),"review")

    def revise(self, actor, key, version, topic):
        if topic not in TOPICS:
            raise ValueError("Unknown topic")
        self._change(actor,key,version,"changes","topic=?, version=version+1, state='draft', planned_at=NULL",(topic,))

    def schedule(self, actor, key, version, when):
        stamp = datetime.fromisoformat(when)
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("Explicit timezone required")
        self._change(actor,key,version,"approved","state='planned', planned_at=?",
                     (stamp.astimezone(timezone.utc).isoformat(),))

    def feedback(self, actor, key, campaign, category):
        self._auth(actor)
        self._campaign(campaign)
        if category not in ACTIONS:
            raise ValueError("Only anonymous synthetic categories accepted")
        with self.db:
            self.db.execute("INSERT INTO social_feedback VALUES(?,?,?,?)",
                            (self.tenant,demo(key),campaign,category))

    def dashboard(self, actor, campaign):
        self._auth(actor,"read")
        self._campaign(campaign)
        posts = [dict(id=r[0],channel=r[1],topic=r[2],caption=TOPICS[r[2]],
                      version=r[3],state=r[4],planned_at=r[5])
                 for r in self.db.execute(
                     "SELECT id,channel,topic,version,state,planned_at FROM social_post WHERE tenant=? AND campaign=? ORDER BY id",
                     (self.tenant,campaign))]
        feedback = [dict(category=k,count=n,proposed_action=ACTIONS[k])
                    for k,n in self.db.execute(
                        "SELECT category,COUNT(*) FROM social_feedback WHERE tenant=? AND campaign=? GROUP BY category ORDER BY COUNT(*) DESC,category",
                        (self.tenant,campaign))]
        return dict(mode=MODE,campaign=campaign,posts=posts,feedback=feedback,published=False)

    def export(self, actor, campaign):
        return json.dumps(self.dashboard(actor,campaign),ensure_ascii=False,sort_keys=True)

    def publish(self, *args, **kwargs):
        raise PermissionError("HOLD: no publication connector or production authorization")


def main():
    from crm.store import CRM
    from guard.policy import Guard
    from crm.beauty_marketing import Marketing
    crm = CRM(":memory:")
    try:
        guard = Guard({"demo-writer":["marketing.DEMO-A.write","marketing.DEMO-A.read"],
                       "demo-owner":["marketing.DEMO-A.review"]})
        m = Marketing(crm,guard,"DEMO-A")
        m.campaign("demo-writer","DEMO-SOCIAL","social")
        s = Social(m)
        s.draft("demo-writer","DEMO-POST","DEMO-SOCIAL","instagram","quality")
        s.review("demo-owner","DEMO-POST",1,True)
        s.schedule("demo-writer","DEMO-POST",1,"2027-01-01T09:00:00-05:00")
        s.feedback("demo-writer","DEMO-FEEDBACK","DEMO-SOCIAL","service")
        print(s.export("demo-writer","DEMO-SOCIAL"))
    finally:
        crm.close()

if __name__ == "__main__":
    main()

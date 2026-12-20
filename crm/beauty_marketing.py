"""EX CRM extension: offline beauty marketing sandbox, never transmits data.

Trusted local test host only; Guard actor labels are not authenticated accounts.
No patient records, contact channels, real content, payment or live publication.
"""
import re
import json

CHANNELS = frozenset(("google_ads", "meta_ads", "local_seo", "social", "email", "sms", "referral"))
ASSETS = frozenset(("photo", "video", "social_post", "website", "business_profile", "review_reply", "chatbot", "clinic_screen", "form"))
PURPOSES = frozenset(("email", "sms", "media", "review"))
MODE = "SYNTHETIC_ONLY"


def demo(value):
    if not isinstance(value, str) or not re.fullmatch(r"DEMO-[A-Z0-9-]{1,64}", value):
        raise ValueError("Synthetic identifier required")
    return value


def amount(value):
    if type(value) is not int or not 0 <= value <= 100_000_000:
        raise ValueError("Invalid simulated CAD cents")
    return value


class Marketing:
    def __init__(self, crm, guard, tenant):
        self.crm, self.guard, self.tenant = crm, guard, demo(tenant)
        self.db = crm.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS marketing_campaign(
            tenant TEXT, id TEXT, channel TEXT NOT NULL, spend INTEGER NOT NULL,
            PRIMARY KEY(tenant,id));
        CREATE TABLE IF NOT EXISTS marketing_lead(
            tenant TEXT, id TEXT, contact TEXT NOT NULL REFERENCES contacts(id),
            campaign TEXT NOT NULL, qualified INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(tenant,id), FOREIGN KEY(tenant,campaign) REFERENCES marketing_campaign(tenant,id));
        CREATE TABLE IF NOT EXISTS marketing_consent(
            tenant TEXT, lead TEXT, purpose TEXT, granted INTEGER NOT NULL,
            PRIMARY KEY(tenant,lead,purpose),
            FOREIGN KEY(tenant,lead) REFERENCES marketing_lead(tenant,id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS marketing_booking(
            tenant TEXT, lead TEXT, slot TEXT NOT NULL,
            PRIMARY KEY(tenant,lead), UNIQUE(tenant,slot),
            FOREIGN KEY(tenant,lead) REFERENCES marketing_lead(tenant,id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS marketing_attribution(
            tenant TEXT, sale TEXT, lead TEXT NOT NULL,
            PRIMARY KEY(tenant,sale),
            FOREIGN KEY(tenant,lead) REFERENCES marketing_lead(tenant,id) ON DELETE CASCADE);
        """)

    def _require(self, actor, permission="write"):
        self.guard.require(actor, "marketing." + self.tenant + "." + permission)

    def _lead(self, key):
        row = self.db.execute("SELECT contact,campaign,qualified FROM marketing_lead WHERE tenant=? AND id=?",
                              (self.tenant,demo(key))).fetchone()
        if row is None:
            raise KeyError(key)
        return row

    def campaign(self, actor, key, channel, spend_minor=0):
        self._require(actor)
        if channel not in CHANNELS:
            raise ValueError("Unknown channel")
        with self.db:
            self.db.execute("INSERT INTO marketing_campaign VALUES(?,?,?,?)",
                            (self.tenant,demo(key),channel,amount(spend_minor)))

    def lead(self, actor, key, campaign):
        self._require(actor)
        key, campaign = demo(key), demo(campaign)
        contact = self.tenant + ":" + key
        # Existing CRM contact table; one transaction so failed campaign cannot leave an orphan.
        with self.db:
            self.db.execute("INSERT INTO contacts(id,name) VALUES(?,?)", (contact,key))
            self.db.execute("INSERT INTO marketing_lead(tenant,id,contact,campaign) VALUES(?,?,?,?)",
                            (self.tenant,key,contact,campaign))

    def qualify(self, actor, key, requested_consultation, eligible_service):
        self._require(actor)
        self._lead(key)
        if type(requested_consultation) is not bool or type(eligible_service) is not bool:
            raise ValueError("Explicit boolean inputs required")
        qualified = int(requested_consultation and eligible_service)
        with self.db:
            self.db.execute("UPDATE marketing_lead SET qualified=? WHERE tenant=? AND id=?",
                            (qualified,self.tenant,key))
        return bool(qualified)

    def consent(self, actor, lead, purpose, granted):
        self._require(actor)
        self._lead(lead)
        if purpose not in PURPOSES or type(granted) is not bool:
            raise ValueError("Explicit purpose and decision required")
        with self.db:
            self.db.execute("""INSERT INTO marketing_consent VALUES(?,?,?,?)
                ON CONFLICT(tenant,lead,purpose) DO UPDATE SET granted=excluded.granted""",
                            (self.tenant,lead,purpose,int(granted)))

    def _consented(self, lead, purpose):
        self._lead(lead)
        return self.db.execute("SELECT granted FROM marketing_consent WHERE tenant=? AND lead=? AND purpose=?",
                               (self.tenant,lead,purpose)).fetchone() == (1,)

    def communication_preview(self, actor, lead, channel):
        self._require(actor)
        if channel not in ("email","sms") or not self._consented(lead,channel):
            raise PermissionError("Purpose-specific opt-in required")
        return {"mode":MODE,"channel":channel,"action":"preview_only","transmitted":False}

    def asset_preview(self, actor, kind, asset_id, lead=None):
        self._require(actor)
        demo(asset_id)
        if kind not in ASSETS:
            raise ValueError("Unknown asset type")
        # Subject-specific assets, including review replies, must have explicit consent.
        if kind in ("photo","video","review_reply") and lead is None:
            raise PermissionError("Subject-specific asset requires consent")
        if lead is not None and not self._consented(lead,"review" if kind=="review_reply" else "media"):
            raise PermissionError("Subject-specific consent required")
        return {"mode":MODE,"kind":kind,"asset":asset_id,"state":"draft","published":False}

    def book(self, actor, lead, slot):
        self._require(actor)
        if not self._lead(lead)[2]:
            raise ValueError("Qualified lead required")
        with self.db:
            self.db.execute("INSERT INTO marketing_booking VALUES(?,?,?)",
                            (self.tenant,lead,demo(slot)))

    def attribute_sale(self, actor, lead, pos, sale):
        self._require(actor)
        self._lead(lead)
        if not self.db.execute("SELECT 1 FROM marketing_booking WHERE tenant=? AND lead=?",
                               (self.tenant,lead)).fetchone():
            raise ValueError("Booking required")
        receipt = pos.receipt(demo(sale))
        if receipt["pod"] != self.tenant or receipt["kind"] != "SALE" or receipt["mode"] != MODE:
            raise ValueError("Only a same-tenant synthetic POS sale")
        with self.db:
            self.db.execute("INSERT INTO marketing_attribution VALUES(?,?,?)",(self.tenant,sale,lead))

    def report(self, actor, campaign, pos):
        self._require(actor,"read")
        row = self.db.execute("SELECT spend FROM marketing_campaign WHERE tenant=? AND id=?",
                              (self.tenant,demo(campaign))).fetchone()
        if row is None:
            raise KeyError(campaign)
        spend = row[0]
        leads, qualified = self.db.execute("SELECT COUNT(*),COALESCE(SUM(qualified),0) FROM marketing_lead WHERE tenant=? AND campaign=?",
                                         (self.tenant,campaign)).fetchone()
        meetings = self.db.execute("""SELECT COUNT(*) FROM marketing_booking b JOIN marketing_lead l
            ON b.tenant=l.tenant AND b.lead=l.id WHERE l.tenant=? AND l.campaign=?""",(self.tenant,campaign)).fetchone()[0]
        sales = [r[0] for r in self.db.execute("""SELECT a.sale FROM marketing_attribution a JOIN marketing_lead l
            ON a.tenant=l.tenant AND a.lead=l.id WHERE l.tenant=? AND l.campaign=?""",(self.tenant,campaign))]
        revenue = 0
        for sale in sales:
            receipt = pos.receipt(sale)
            if receipt["pod"] != self.tenant or receipt["kind"] != "SALE" or receipt["mode"] != MODE:
                raise ValueError("Attribution source mismatch")
            revenue += receipt["subtotal_minor"]
            for refund, in pos.db.execute("SELECT id FROM pos_events WHERE original=? AND pod=? AND kind='REFUND'",(sale,self.tenant)):
                revenue -= pos.receipt(refund)["subtotal_minor"]
        return {"mode":MODE,"currency":"CAD","spend_minor":spend,"leads":leads,"qualified":qualified,
                "bookings":meetings,"attributed_sales":len(sales),"net_revenue_minor":revenue,
                "cost_per_booking_minor":round(spend/meetings,2) if meetings else None,
                "roas":round(revenue/spend,4) if spend else None,
                "attribution":"explicit_sale_link_not_causal"}

    def export(self, actor):
        self._require(actor,"read")
        tables = ("campaign","lead","consent","booking","attribution")
        return json.dumps({"mode":MODE,"tenant":self.tenant,**{
            table: self.db.execute("SELECT * FROM marketing_"+table+" WHERE tenant=? ORDER BY 2,3",
                                   (self.tenant,)).fetchall() for table in tables}},sort_keys=True)

    def erase_lead(self, actor, lead):
        self._require(actor)
        contact,_,_ = self._lead(lead)
        with self.db:
            self.db.execute("DELETE FROM marketing_lead WHERE tenant=? AND id=?",(self.tenant,lead))
            self.db.execute("DELETE FROM interactions WHERE contact=?",(contact,))
            self.db.execute("DELETE FROM contacts WHERE id=?",(contact,))

    def plan_task(self, actor, board, key, kind, owner):
        self._require(actor)
        if kind not in ASSETS:
            raise ValueError("Unknown asset")
        board.add(self.tenant+":"+demo(key),"Draft "+kind,demo(owner))
        return self.tenant+":"+key

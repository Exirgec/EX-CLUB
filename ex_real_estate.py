"""EX REAL ESTATE — MIT, EX CLUB sandbox.
Run: python ex_real_estate.py --test
Register: register_real_estate(conductor)
No live MLS, customer storage, publication or outgoing communications.
"""
import json
import sys
import unittest
from decimal import Decimal, InvalidOperation

MODE = "SYNTHETIC_ONLY"
SKILL = "ex-real-estate"
CAPABILITIES = {
    "EX Branding": ["listing_page", "agent_brand", "landing_page"],
    "EX CRM": ["lead_intake", "lead_activity", "lead_routing"],
    "EX Design": ["social_draft", "print_draft", "newsletter_draft"],
    "EX Automate": ["listing_search", "map_points", "listing_import_contract"],
    "EX M2M": ["follow_up_task"]
}
LISTINGS = (
    {"id": "DEMO-001", "title": "Demo maple home", "area": "Demo North",
     "price": 850000, "beds": 3, "status": "active", "agent": "demo-agent-1",
     "lat": 43.85, "lon": -79.29},
    {"id": "DEMO-002", "title": "Demo cedar condo", "area": "Demo South",
     "price": 520000, "beds": 2, "status": "active", "agent": "demo-agent-2",
     "lat": 43.82, "lon": -79.31},
    {"id": "DEMO-003", "title": "Demo birch home", "area": "Demo North",
     "price": 760000, "beds": 3, "status": "sold", "agent": "demo-agent-1",
     "lat": 43.84, "lon": -79.30},
)
BRAND = {"name": "Demo Brokerage", "color": "#643B87"}

def _listing(listing_id):
    for listing in LISTINGS:
        if listing["id"] == listing_id:
            return dict(listing)
    raise ValueError("Unknown synthetic listing")

def search(area=None, max_price=None, min_beds=0, status="active"):
    if status not in ("active", "sold", "all"):
        raise ValueError("Invalid status")
    try:
        maximum = Decimal(str(max_price)) if max_price is not None else Decimal("Infinity")
        minimum = int(min_beds)
        if maximum.is_nan() or maximum < 0 or minimum < 0:
            raise ValueError("Invalid filter")
    except (InvalidOperation, TypeError) as exc:
        raise ValueError("Invalid filter") from exc
    return [dict(x) for x in LISTINGS if
            (not area or x["area"].casefold() == str(area).casefold())
            and x["price"] <= maximum and x["beds"] >= minimum
            and (status == "all" or x["status"] == status)]

def drafts(listing_id):
    item = _listing(listing_id)
    label = f'{item["title"]} | CAD {item["price"]:,} | {item["beds"]} bedrooms'
    return {
        "listing_page": {"heading": item["title"], "details": item, "brand": BRAND.copy()},
        "landing_page": {"intent": "request_showing", "listing_id": listing_id,
                         "fields": ["demo_lead_id", "consent"], "submit": "disabled"},
        "social_draft": f'DEMO • {label}',
        "print_draft": {"heading": label, "status": item["status"], "brand": BRAND.copy()},
        "newsletter_draft": {"subject": "Demo property update", "body": label},
        "publication": "DISABLED"
    }

def lead_intake(listing_id, demo_lead_id, consent=False):
    item = _listing(listing_id)
    # Only fixed synthetic identifiers; never accept names, email or phone.
    if demo_lead_id not in ("DEMO-LEAD-1", "DEMO-LEAD-2"):
        raise ValueError("Only fixed synthetic lead identifiers allowed")
    if consent is not True:
        return {"status": "DECLINED", "lead": None, "follow_up_task": None}
    return {"status": "ACCEPTED_DEMO",
            "lead": {"id": demo_lead_id, "listing_id": listing_id,
                     "activity": ["request_showing"], "assigned_agent": item["agent"]},
            "follow_up_task": {"id": f"{demo_lead_id}:{listing_id}:showing",
                               "owner": item["agent"], "status": "DEMO_PENDING",
                               "action": "Review showing request"}}

def handle(task):
    if not isinstance(task, dict) or task.get("mode") != MODE:
        raise ValueError("Synthetic mode must be explicit")
    op = task.get("op")
    allowed = {
        "search": {"area", "max_price", "min_beds", "status"},
        "map": {"area", "max_price", "min_beds", "status"},
        "draft": {"listing_id"},
        "lead": {"listing_id", "demo_lead_id", "consent"},
        "capabilities": set(),
        "mls_import": set()
    }
    if op not in allowed or set(task) - {"mode", "op"} - allowed[op]:
        raise ValueError("Unsupported operation or fields")
    args = {k: v for k, v in task.items() if k not in ("mode", "op")}
    if op in ("search", "map"):
        items = search(**args)
        result = items if op == "search" else [
            {k: x[k] for k in ("id", "title", "lat", "lon", "price")} for x in items]
    elif op == "draft":
        result = drafts(**args)
    elif op == "lead":
        result = lead_intake(**args)
    elif op == "capabilities":
        result = CAPABILITIES
    else:
        result = {"status": "HOLD_LICENSE_AND_ADAPTER", "imported": 0}
    return {"mode": MODE, "operation": op, "result": result}

def register_real_estate(conductor):
    conductor.register(SKILL, handle)

class Tests(unittest.TestCase):
    def test_search(self):
        self.assertEqual([x["id"] for x in search(max_price=600000)], ["DEMO-002"])
    def test_status(self):
        self.assertEqual(len(search(status="sold")), 1)
        self.assertEqual(len(search(status="all")), 3)
    def test_area(self):
        self.assertEqual(len(search(area="demo north", min_beds=3)), 1)
    def test_map(self):
        points = handle({"mode": MODE, "op": "map"})["result"]
        self.assertEqual(len(points), 2)
        self.assertIn("lat", points[0])
    def test_single_source_drafts(self):
        d = drafts("DEMO-001")
        self.assertIn("850,000", d["social_draft"])
        self.assertIn("850,000", d["print_draft"]["heading"])
        self.assertIn("850,000", d["newsletter_draft"]["body"])
        self.assertEqual(d["listing_page"]["details"]["price"], 850000)
        self.assertEqual(d["publication"], "DISABLED")
    def test_consent(self):
        self.assertIsNone(lead_intake("DEMO-001", "DEMO-LEAD-1")["lead"])
    def test_routing(self):
        lead = lead_intake("DEMO-002", "DEMO-LEAD-1", True)
        self.assertEqual(lead["lead"]["assigned_agent"], "demo-agent-2")
        self.assertEqual(lead["follow_up_task"]["owner"], "demo-agent-2")
    def test_reject_real_contact(self):
        with self.assertRaises(ValueError):
            lead_intake("DEMO-001", "real@example.invalid", True)
    def test_block_live(self):
        with self.assertRaises(ValueError):
            handle({"mode": "LIVE", "op": "search"})
    def test_mls(self):
        self.assertEqual(handle({"mode": MODE, "op": "mls_import"})["result"]["imported"], 0)
    def test_invalid_listing(self):
        with self.assertRaises(ValueError):
            drafts("OTHER")
    def test_conductor(self):
        from ex_club import Conductor
        c = Conductor()
        try:
            register_real_estate(c)
            response = c.conduct({"mode": MODE, "op": "search"}, [SKILL])
            self.assertEqual(response["status"], "DONE")
            self.assertEqual(len(response["output"]["result"]), 2)
            self.assertEqual(c.db.execute("SELECT count(*) FROM receipts").fetchone()[0], 1)
        finally:
            c.close()

if __name__ == "__main__":
    if "--test" in sys.argv:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print(json.dumps(handle({"mode": MODE, "op": "draft", "listing_id": "DEMO-001"}), indent=2))


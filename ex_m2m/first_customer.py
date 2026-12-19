"""Read-only first-customer test: import a connected board export into EX M2M.

The local actor imports snapshots; "done" means ingestion only, never task
completion, authentic agent execution, or approval. The raw snapshot and DB
must stay private. Do not commit either to a public repository.
"""
import argparse
import hashlib
import json
from pathlib import Path
from .queue import Queue

OPERATOR = "local-import-operator"

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def expect_denied(operation):
    try:
        operation()
    except ValueError:
        return
    raise AssertionError("operation unexpectedly allowed")

def run(snapshot, db_path):
    raw = Path(snapshot).read_bytes()
    board = json.loads(raw)
    items = board["items"]
    require(bool(items), "empty snapshot")
    require(board["pagination"]["has_more"] is False, "snapshot is incomplete")
    require(len({str(x["id"]) for x in items}) == len(items), "duplicate source ID")
    require(not Path(db_path).exists(), "use a fresh private database")
    q = Queue(str(db_path))
    keys = []
    try:
        q.register(OPERATOR)
        for item in items:
            key = "import:" + str(item["id"])
            q.submit(key, OPERATOR, "Read-only board snapshot ingestion", keys[-1] if keys else None)
            keys.append(key)
        if len(keys) > 1:
            expect_denied(lambda: q.claim(keys[1], OPERATOR))
        expect_denied(lambda: q.claim(keys[0], "unauthorized-test-label"))
        expect_denied(lambda: q.finish(keys[0], OPERATOR, {}))
        for key, item in zip(keys, items):
            q.claim(key, OPERATOR)
            result = {"source_id":str(item["id"]), "source_name":item["name"],
                      "source_columns":item.get("column_values", {}),
                      "scope":"snapshot_import_only"}
            receipt = q.finish(key, OPERATOR, result)
            require(receipt["sha256"] == digest(result), "receipt digest mismatch")
        expect_denied(lambda: q.claim(keys[0], OPERATOR))
    finally:
        q.db.close()
    reopened = Queue(str(db_path))
    try:
        rows = reopened.list()
        require(len(rows) == len(items), "persisted count mismatch")
        originals = {str(i["id"]): i for i in items}
        for _, actor, state, receipt_json in rows:
            receipt = json.loads(receipt_json)
            result = receipt["result"]
            source = originals[result["source_id"]]
            require(actor == OPERATOR and state == "done", "import not complete")
            require(receipt["sha256"] == digest(result), "persisted receipt mismatch")
            require(result["source_name"] == source["name"], "name not preserved")
            require(result["source_columns"] == source.get("column_values", {}), "source status not preserved")
        return {"scope":"read-only customer snapshot import; single local operator",
                "source_items":len(items), "imported_receipts":len(rows),
                "persistent_receipts_verified":len(rows),
                "wrong_actor_denied":True,"premature_finish_denied":True,
                "dependency_checked":len(keys)>1,"repeat_claim_denied":True,
                "source_snapshot_sha256":hashlib.sha256(raw).hexdigest(),
                "independent_agents_verified":False,"production_approval":False}
    finally:
        reopened.db.close()

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, help="Private board export JSON")
    p.add_argument("--db", required=True, help="New private SQLite database")
    a = p.parse_args()
    print(json.dumps(run(a.input, a.db), sort_keys=True, indent=2))

"""Read-only EX Recovery inspection. Does not replay, claim, or approve work."""
import argparse
from contextlib import closing
import json
import sqlite3
import time
from pathlib import Path
from skills.catalog import validate

def inspect(db_path, mission_id, now=None):
    if not isinstance(mission_id, str) or not mission_id:
        raise ValueError("mission_id required")
    path = Path(db_path).resolve(strict=True)
    now = time.time() if now is None else now
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        row = db.execute(
            "SELECT state,attempts,max_attempts,ready,lease,receipt,payload FROM jobs WHERE id=?",
            (mission_id,)).fetchone()
    result = {"mission_id": mission_id, "inspection_only": True}
    if row is None:
        return dict(result, state="not_found", next_action="FIND_AUTHORIZED_RECORD")
    state, attempts, limit, ready, lease, receipt, raw = row
    try:
        pure = validate(json.loads(raw))["kind"] in ("health", "sha256")
    except (ValueError, TypeError, KeyError):
        pure = False
    if state == "done":
        action = "PRESERVE_COMPLETED" if receipt else "RECONCILE_MISSING_EVIDENCE"
    elif state == "held":
        action = "HOLD"
    elif state == "running" and lease is not None and lease > now:
        action = "WAIT_ACTIVE_LEASE"
    elif state in ("uncertain", "running"):
        action = "EXISTING_RECOVERY_ELIGIBLE" if pure and attempts < limit else "RECONCILE_NO_REPLAY"
        if state == "running" and lease is None:
            action = "RECONCILE_NO_REPLAY"
    elif state == "pending":
        action = "READY_FOR_AUTHORIZED_WORKER" if pure and attempts < limit and ready <= now else "WAIT_OR_RECONCILE"
    elif state == "failed":
        action = "RECONCILE_FAILURE"
    else:
        action = "RECONCILE_UNKNOWN_STATE"
    return dict(result, state=state, attempts=attempts, max_attempts=limit,
                receipt_present=receipt is not None, next_action=action)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--mission-id", required=True)
    args = parser.parse_args()
    print(json.dumps(inspect(args.db, args.mission_id), sort_keys=True))

if __name__ == "__main__":
    main()

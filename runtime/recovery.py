"""Sandbox recovery: only registered pure handlers may be replayed."""
import json
import time
from skills.catalog import validate

def recover(queue):
    db=queue.db
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("UPDATE jobs SET state='uncertain' WHERE state='running' AND lease<=?",(time.time(),))
        count=0
        for key,raw in db.execute("SELECT id,payload FROM jobs WHERE state='uncertain' AND attempts<max_attempts").fetchall():
            try:
                payload=validate(json.loads(raw))
            except (ValueError,TypeError):
                continue
            if payload["kind"] not in ("health","sha256"):
                continue
            count+=db.execute("UPDATE jobs SET state='pending',ready=?,lease=NULL,token=NULL WHERE id=? AND state='uncertain'",(time.time(),key)).rowcount
        db.execute("COMMIT")
        return count
    except BaseException:
        db.execute("ROLLBACK")
        raise

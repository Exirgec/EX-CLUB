"""Candidate D1 adapter; requires an authenticated host and EX_BOX binding."""
import hashlib
import json

async def put_receipt(db, key, event):
    payload = json.dumps(event, sort_keys=True, ensure_ascii=False, allow_nan=False)
    digest = hashlib.sha256(payload.encode()).hexdigest()
    await db.prepare("INSERT OR IGNORE INTO receipts(job_key,payload,sha256) VALUES (?,?,?)").bind(key,payload,digest).run()
    row = await db.prepare("SELECT sha256 FROM receipts WHERE job_key=?").bind(key).first("sha256")
    if row != digest:
        raise ValueError("Receipt conflict")
    return {"key":key,"sha256":digest}

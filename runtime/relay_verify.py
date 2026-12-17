"""RELAY-001 byte-and-chain verifier. No receipts are created by this module.

Input bytes must come from the committed mission and receipts, and step1_commit
from the actual Git history. A structural pass never proves worker identity,
independent wakeup, autonomous execution, cost or Groki's independent audit.
"""
import hashlib
import json
import re
from datetime import datetime, timezone

REQUIRED = {"mission_id", "step", "agent", "claimed_at_utc", "completed_at_utc",
            "mission_sha256", "previous_receipt_sha256", "previous_receipt_commit",
            "output", "human_relay", "human_approval", "status"}

def _digest(data):
    return hashlib.sha256(data).hexdigest()

def _pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON key: " + k)
        result[k] = v
    return result

def _read(data):
    value = json.loads(data.decode("utf-8"), object_pairs_hook=_pairs)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value

def _utc(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be a string")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() != timezone.utc.utcoffset(dt):
        raise ValueError("Timestamp must be UTC")
    return dt

def verify(mission_bytes, step1_bytes, step2_bytes, step1_commit):
    """Check structural integrity only; external audit gates remain separate."""
    if not isinstance(step1_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", step1_commit):
        raise ValueError("Supply the full actual step 1 commit SHA")
    mission = _read(mission_bytes)
    a, b = _read(step1_bytes), _read(step2_bytes)
    if mission.get("mission_id") != "EXIR-RELAY-001":
        raise ValueError("Wrong mission")
    mission_hash = _digest(mission_bytes)
    for i, receipt in enumerate((a, b), 1):
        if not REQUIRED.issubset(receipt):
            raise ValueError("Missing required receipt fields")
        if receipt["mission_id"] != mission["mission_id"] or type(receipt["step"]) is not int or receipt["step"] != i:
            raise ValueError("Wrong mission or step")
        if receipt["agent"] != mission["step" + str(i)]["agent"]:
            raise ValueError("Declared agent mismatch")
        if receipt["mission_sha256"] != mission_hash:
            raise ValueError("Mission hash mismatch")
        if receipt["human_relay"] is not False or receipt["human_approval"] is not False:
            raise ValueError("Human intervention declared or unverified")
        if receipt["status"] not in {"success", "completed", "done"} or not receipt["output"]:
            raise ValueError("Receipt is not a completed output")
        if _utc(receipt["claimed_at_utc"]) > _utc(receipt["completed_at_utc"]):
            raise ValueError("Invalid step chronology")
    if a["agent"] == b["agent"]:
        raise ValueError("Declared agents must differ")
    if a["previous_receipt_sha256"] is not None or a["previous_receipt_commit"] is not None:
        raise ValueError("Unexpected previous receipt in step 1")
    if b["previous_receipt_sha256"] != _digest(step1_bytes) or b["previous_receipt_commit"] != step1_commit:
        raise ValueError("Step 2 previous receipt linkage mismatch")
    if _utc(b["claimed_at_utc"]) < _utc(a["completed_at_utc"]):
        raise ValueError("Step 2 predates step 1 completion")
    return {"status": "STRUCTURAL_PASS_ONLY", "mission_sha256": mission_hash,
            "step1_sha256": _digest(step1_bytes), "step2_sha256": _digest(step2_bytes),
            "step1_commit": step1_commit, "independent_audit_required": True}

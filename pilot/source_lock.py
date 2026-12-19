"""Read-only answer gate for the existing EX PILOT.

The host, not the model, supplies a trusted registry connector. The connector
must independently resolve the current directive, full text, amendments,
authority and publication permission on EVERY read; no cached model claims.
This gate does not authenticate a connector or intercept other chat surfaces.
"""
import hashlib
import json
from uuid import uuid4


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


class SourceLock:
    def __init__(self, reader, box):
        self._reader = reader
        self._box = box

    def _read(self, tenant, topic):
        try:
            data = self._reader(tenant, topic)
            # Freeze the connector response before a later read can mutate it.
            return json.loads(json.dumps(data, ensure_ascii=False, allow_nan=False))
        except Exception:
            return None

    @staticmethod
    def _check(data, tenant, topic):
        if not isinstance(data, dict) or data.get("reachable") is not True:
            return "HOLD_REGISTRY"
        if data.get("tenant") != tenant or data.get("topic") != topic:
            return "HOLD_SCOPE"
        if data.get("complete") is not True or data.get("conflict") is not False:
            return "HOLD_SOURCE"
        if data.get("status") != "APPROVED":
            return "HOLD_AUTHORITY"
        for key in ("registry_revision", "directive_id", "directive_revision",
                    "original_text", "source_id", "source_revision", "clause"):
            if not isinstance(data.get(key), str) or not data[key].strip():
                return "HOLD_SOURCE"
        if data.get("amendments_complete") is not True:
            return "HOLD_SOURCE"
        if data.get("verified_clause") is not True or "value" not in data:
            return "HOLD_EVIDENCE"
        if data.get("can_disclose") is not True:
            return "HOLD_PERMISSION"
        if topic == "active_domains":
            # Only approved, complete structured domain list; derive count,
            # never accept a number or a free-text guess from the model.
            value = data["value"]
            if (not isinstance(value, list) or not value
                or any(not isinstance(v,str) or not v or v != v.lower()
                       or "." not in v or any(c.isspace() for c in v) for v in value)
                or len(set(value)) != len(value)):
                return "HOLD_EVIDENCE"
        return "READY"

    def answer(self, tenant, topic):
        if not isinstance(tenant,str) or not tenant.strip() or not isinstance(topic,str) or not topic.strip():
            raise ValueError("Tenant and topic required")
        first = self._read(tenant,topic)
        status = self._check(first,tenant,topic)
        if status == "READY":
            latest = self._read(tenant,topic)
            status = self._check(latest,tenant,topic)
            if status == "READY" and digest(first) != digest(latest):
                status = "HOLD_CHANGED"
        # A failure to record evidence must never return a substantive answer.
        event = {"status":status,"scope_sha256":digest([tenant,topic]),
                 "source_sha256":digest(first) if first is not None else None}
        try:
            receipt = self._box.put("source-lock:"+uuid4().hex,event)
        except Exception:
            return {"status":"HOLD_RECEIPT"}
        result = {"status":status,"receipt":receipt}
        if status == "READY":
            result["value"] = first["value"]
            if topic == "active_domains":
                result["count"] = len(first["value"])
            result["source"] = {k:first[k] for k in ("source_id","source_revision","clause",
                                                    "directive_id","directive_revision","registry_revision")}
        return result

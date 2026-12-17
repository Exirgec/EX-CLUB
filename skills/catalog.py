"""EX Skills: explicit local skill contracts; no arbitrary code execution."""
from types import MappingProxyType

CATALOG = MappingProxyType({
    "health": ("1.0.0", frozenset({"kind"})),
    "sha256": ("1.0.0", frozenset({"kind", "text"})),
})

def describe():
    return [{"id": k, "version": v[0], "fields": sorted(v[1])}
            for k,v in sorted(CATALOG.items())]

def validate(payload):
    if not isinstance(payload, dict):
        raise ValueError("Object required")
    kind = payload.get("kind")
    if not isinstance(kind,str) or kind not in CATALOG:
        raise ValueError("Unknown skill")
    if set(payload) != CATALOG[kind][1]:
        raise ValueError("Invalid skill fields")
    if kind == "sha256":
        if not isinstance(payload["text"],str) or len(payload["text"]) > 100000:
            raise ValueError("Invalid text")
    return dict(payload)

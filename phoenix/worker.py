"""Run approved local tasks without paid APIs."""
import argparse
import hashlib
import json
from phoenix.engine import Queue

from skills.catalog import validate
from runtime.recovery import recover

def execute(payload):
    payload = validate(payload)
    kind = payload.get("kind")
    if kind == "health":
        return {"kind": kind, "status": "ok"}
    if kind == "sha256":
        value = payload["text"]
        return {"kind": kind, "sha256": hashlib.sha256(value.encode("utf-8")).hexdigest()}
    raise ValueError("Unregistered handler")

def run_once(queue):
    recover(queue)
    job = queue.claim()
    if job is None:
        return False
    key, payload, token = job
    try:
        evidence = execute(payload)
    except Exception as exc:
        queue.fail(key, token, exc, retry_safe=False)
    else:
        if not queue.complete(key, token, evidence):
            raise RuntimeError("Lease lost; reconciliation required")
    return True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--health", action="store_true")
    args = parser.parse_args()
    queue = Queue(args.db)
    try:
        if args.health:
            import uuid
            key = "health-" + uuid.uuid4().hex
            queue.submit(key, {"kind": "health"})
            run_once(queue)
            status = queue.status(key)
            print(json.dumps(status))
            if status[0] != "done":
                raise SystemExit(1)
        else:
            while run_once(queue):
                pass
    finally:
        queue.close()

if __name__ == "__main__":
    main()

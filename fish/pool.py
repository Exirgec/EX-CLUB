"""Development-only Fish worker using the Phoenix durable queue."""
import argparse
import json
import uuid
from phoenix.engine import Queue
from fish.__main__ import execute

URL = "https://example.com"
ORIGINS = ["https://example.com"]

def smoke(queue, reader=None):
    key = "fish-" + uuid.uuid4().hex
    queue.submit(key, {"kind": "fish.read"})
    job = queue.claim(lease_seconds=120)
    if job is None:
        raise RuntimeError("No job")
    job_id, payload, token = job
    if job_id != key or payload != {"kind": "fish.read"}:
        raise RuntimeError("Dedicated smoke queue required")
    try:
        receipt = execute(URL, ORIGINS) if reader is None else execute(URL, ORIGINS, reader)
    except Exception:
        queue.fail(key, token, "Fish read failed")
        raise
    if not queue.complete(key, token, receipt):
        raise RuntimeError("Lease lost")
    return queue.status(key)

def main():
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        queue = Queue(str(Path(directory) / "fish.db"))
        try:
            print(json.dumps(smoke(queue)))
        finally:
            queue.close()

if __name__ == "__main__":
    main()

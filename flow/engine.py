"""EX Flow: deterministic orchestration over Phoenix's durable queue."""
from phoenix.engine import Queue
import hashlib
import json

class Flow:
    def __init__(self, queue):
        self.queue = queue

    def advance(self, name, steps):
        if not name or not steps:
            raise ValueError("Workflow name and steps required")
        for step in steps:
            if not isinstance(step, dict) or step.get("kind") not in ("health", "sha256"):
                raise ValueError("Unsupported step")
        manifest = json.dumps(steps, sort_keys=True, separators=(",", ":"))
        version = hashlib.sha256(manifest.encode()).hexdigest()
        for index, payload in enumerate(steps):
            key = "flow:" + name + ":" + version + ":" + str(index)
            self.queue.submit(key, payload)
            state = self.queue.status(key)[0]
            if state != "done":
                return {"state": state, "step": index, "job": key, "version": version}
        return {"state": "done", "steps": len(steps), "version": version}

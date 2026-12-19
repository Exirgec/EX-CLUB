"""Local approval gate; caller identity must be authenticated by host."""
import hashlib
import json

class Pilot:
    def __init__(self, queue, box, approvers, registry_reader=None):
        self.queue = queue
        self.box = box
        self.approvers = frozenset(approvers)
        from pilot.source_lock import SourceLock
        self._source_lock = SourceLock(registry_reader or (lambda tenant, topic: None), box)
        if not self.approvers:
            raise ValueError("Approvers required")
    def answer(self, tenant, topic):
        """Registry-dependent facts only; no model-generated claim or cache."""
        return self._source_lock.answer(tenant, topic)

    def propose(self, key, payload):
        if payload.get("kind") not in ("health","sha256"):
            raise ValueError("Handler not authorized")
        encoded = json.dumps(payload, sort_keys=True)
        job = "pilot:" + hashlib.sha256((key+"\0"+encoded).encode()).hexdigest()
        self.queue.submit(job,payload,approval=True)
        self.box.put(job,{"event":"proposed","payload":payload})
        return job
    def approve(self, job, actor):
        if actor not in self.approvers or not job.startswith("pilot:"):
            raise PermissionError("Approval denied")
        status = self.queue.status(job)
        if status is None or status[0] != "held":
            return False
        self.box.put(job,{"event":"approval_intent","actor":actor})
        accepted = self.queue.approve(job)
        self.box.put(job,{"event":"approval_result","actor":actor,"accepted":accepted})
        return accepted

"""EX CLUB by EXIR | v0.1.0 | One for All, All for One."""
import json
import sqlite3
import uuid

class Conductor:
    def __init__(self, path="ex_club.sqlite"):
 self.db = sqlite3.connect(path)
 self.db.execute("CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, agent TEXT, skill TEXT, status TEXT, result TEXT)")
 self.agents = {}

    def register(self, name, skills, handler):
 self.agents[ ame] = (set(skills), handler)

    def conduct(self, mission, score):
        """Execute an explicit score of (agent, skill) pairs in order."""
        if not score:
            raise ValueError("empty score")
        for ame, skill in score:
            if ame not in self.agents or skill not in self.agents[ ame][0]:
                raise PermissionError("unregistered agent or skill")
 correlation = str(uuid.uuid4())
 receipts = []
        current = mission
        for index, ( ame, skill) in enumerate(score):
 jid = correlation + ":" + str(index)
            with self.db:
 self.db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?)", (jid, name, skill, "RUNNING", None))
            try:
 current = self.agents[ ame][1](skill, current)
 encoded = json.dumps(current, ensure_ascii=False)
 status = "DONE"
            except Exception:
 encoded = json.dumps({"error": "handler failed"})
 status = "FAILED"
            with self.db:
 self.db.execute("UPDATE receipts SET status=?, result=? WHERE id=?", (status, encoded, jid))
 receipts.append({"job_id": jid, "agent": name, "skill": skill, "status": status})
            if status == "FAILED":
                return {"correlation_id": correlation, "status": status, "receipts": receipts}
        return {"correlation_id": correlation, "status": "DONE", "receipts": receipts, "output": current}

    def close(self):
 self.db.close()

def demo():
 c = Conductor(":memory:")
 c.register("Gemini-mock", ["design"], lambda s, p: {"proposal": p})
 c.register("Claude-mock", ["review"], lambda s, p: {"reviewed": p})
 result = c.conduct("synthetic mission", [("Gemini-mock", "design"), ("Claude-mock", "review")])
    assert result["status"] == "DONE" and len(result["receipts"]) == 2
    print(json.dumps({"mode": "MOCK_ONLY", **result}, indent=2))
 c.close()

if __name__ == "__main__":
    demo()

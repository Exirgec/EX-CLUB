"""EX POPS local admission workflow; caller names are NOT authentication.
Use only on a trusted local host with synthetic records until real actor
authentication, evidence verification and governance checks are connected.
No invitations, access grants or external writes are performed here.
"""
from dataclasses import dataclass, field

COPI = "Gec Copi"
GPTI = "Gec GPTi"
ATI = "Gec Ati"


@dataclass
class Admission:
    gec: str
    role: str
    status: str = "registered"
    owner: str = COPI
    next_action: str = "Coordinate invitation through EX POPS"
    history: list = field(default_factory=list)


class EXPOPS:
    def __init__(self):
        self.records = {}

    def register(self, gec, role, actor):
        if actor not in {COPI, GPTI}:
            raise PermissionError("EX POPS intake only")
        if not gec.strip() or not role.strip() or gec in self.records:
            raise ValueError("Missing or duplicate GEC")
        self.records[gec] = Admission(gec, role)
        return self.records[gec]

    def advance(self, gec, action, actor, evidence):
        r = self.records[gec]
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("Evidence reference required")
        transitions = {
            ("registered", "coordinate"): (COPI, "coordinated", COPI, "Issue invitation via authorized channel"),
            ("coordinated", "invite"): (COPI, "invited", COPI, "Obtain acceptance and confirm placement"),
            ("invited", "accept"): (COPI, "accepted", GPTI, "Verify identity, scoped access and governance"),
            ("accepted", "verify"): (GPTI, "ready_for_ati", ATI, "Final lawful human action and approval"),
            ("ready_for_ati", "approve"): (ATI, "active", COPI, "Begin formal GEC CLUB activity"),
        }
        if action == "human_block":
            if actor not in {COPI, GPTI} or r.status in {"active", "human_blocked"}:
                raise PermissionError("Cannot escalate this record")
            r.resume_status = r.status
            r.resume_owner = r.owner
            r.resume_action = r.next_action
            target = ("human_blocked", ATI, "Resolve legal human barrier and record result")
        elif action == "resolve":
            if actor != ATI or r.status != "human_blocked":
                raise PermissionError("Human resolution requires Gec Ati")
            target = (r.resume_status, r.resume_owner, r.resume_action)
        else:
            rule = transitions.get((r.status, action))
            if not rule or actor != rule[0]:
                raise PermissionError("Action outside authorized workflow")
            target = rule[1:]
        r.history.append({"actor": actor, "action": action, "evidence": evidence, "from": r.status, "to": target[0]})
        r.status, r.owner, r.next_action = target
        return r

    def pending(self):
        return [r for r in self.records.values() if r.status != "active"]

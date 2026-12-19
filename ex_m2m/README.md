# EX M2M — local mission management

MIT licensed; Python 3, SQLite, no paid dependencies. Candidate local operator edition, not production-approved. Keep the database outside the repository. Agent names are local labels, not authenticated identities. No automatic external actions or authorization bypass.

```sh
git clone https://github.com/Exirgec/EX-CLUB.git
cd EX-CLUB
python3 -m ex_m2m --db ../private-missions.sqlite register operator
python3 -m ex_m2m --db ../private-missions.sqlite submit task-1 operator 'Prepare local inventory'
python3 -m ex_m2m --db ../private-missions.sqlite claim task-1 operator
python3 -m ex_m2m --db ../private-missions.sqlite finish task-1 operator '{"artifact":"local inventory"}'
python3 -m ex_m2m --db ../private-missions.sqlite list
```

Only record completion after the authorized work actually finishes. This tool does not grant authority to execute work. Use existing EXIR governance for real missions. Do not commit private data. Multi-agent authentication and hosted operation are not included.

## Private browser dashboard — candidate v0.2

The candidate extends the **existing** SQLite queue rather than introducing another
project manager or storing data in browser localStorage. A trusted local operator
can manage projects, priority, deadlines, dependencies, blockers, local evidence,
audit history and private JSON export. The dashboard is Persian (RTL).

From this candidate branch, with Python 3.10+:

```sh
mkdir -p ../exir-private/evidence
python3 -m ex_m2m.web --db ../exir-private/missions.sqlite --evidence ../exir-private/evidence
```

Open http://127.0.0.1:8765 on the computer running the command. It listens on loopback
only. Never expose this service through a reverse proxy or bind it publicly. Keep
the database and evidence folder outside the public repository. No new subscription,
cloud service, API key or network request is needed.

Each project + job key is unique. Repeat submissions of identical scope are
idempotent; a different scope with the same key is rejected. Dependencies must
have locally verified evidence. After 60 minutes without a recorded heartbeat,
the running mission is blocked and routed to a suggested recovery skill without
changing the responsible owner. While the server runs it checks every 15 seconds;
on restart it catches up. No external action is triggered.

To record a deliverable, put a real artifact in the private evidence folder and
enter its relative path. The application hashes the actual file at submission
and checks it again at operator confirmation. This is local artifact integrity,
not an independent audit, semantic correctness, secured multi-user identity or
production authorization. The legacy CLI cannot claim/finish dashboard missions.
Imported legacy snapshots are not counted as completed project work. A missed
deadline is visible; it does not automatically authorize an external action.

Run checks:

```sh
python3 -m unittest ex_m2m.test_board ex_m2m.test_first_customer ex_m2m.knowledge -v
python3 ex_m2m/queue.py
node --check ex_m2m/dashboard.js
```

This candidate is NOT the existing public worker; it does not deploy to it.
Authenticated private multi-agent execution, the trusted registry/approval gate,
and independent audit remain separate acceptance gates.

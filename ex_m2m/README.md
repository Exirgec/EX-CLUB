# EX M2M — local mission management

MIT licensed; Python 3, SQLite, no paid dependencies. Candidate local operator edition, not production-approved. Keep the database outside the repository. Agent names are local labels, not authenticated identities. No automatic external actions or authorization bypass.

```sh
git clone --branch feature/ex-m2m-mvp https://github.com/Exirgec/EX-CLUB.git
cd EX-CLUB
python3 -m ex_m2m --db ../private-missions.sqlite register operator
python3 -m ex_m2m --db ../private-missions.sqlite submit task-1 operator 'Prepare local inventory'
python3 -m ex_m2m --db ../private-missions.sqlite claim task-1 operator
python3 -m ex_m2m --db ../private-missions.sqlite finish task-1 operator '{"artifact":"local inventory"}'
python3 -m ex_m2m --db ../private-missions.sqlite list
```

Only record completion after the authorized work actually finishes. This tool does not grant authority to execute work. Use existing EXIR governance for real missions. Do not commit private data. Multi-agent authentication and hosted operation are not included.

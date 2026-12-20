# EX AGENCY — local candidate v0.1
Status: DRAFT / HOLD production, publication and main merge.
Reference: public https://www.joinagency.co/ (independent implementation; no third-party data, code, API, membership or subscription).
Proposed scope: independent businesses with vetted members; circle capacity 9; overlapping market tags excluded; explicit consent and recipient acceptance; atomic capacity allocation; duplicate-safe local M2M planning. The market tag is a prototype proxy for conflict of interest, not an authoritative competition assessment. Capacity units are abstract, not money.
Run with Python 3.12 (stdlib only). Use the ex_agency/ module alongside the existing EX CLUB package ex_m2m/ from commit 1dd965bda092130520c286aaba49a6e3b420cad5. Run:
    python -m unittest ex_agency.test_network -v
Tested using exact retrieved board.py and queue.py from that commit. Existing code is deliberately not bundled. Tests require no network.
Trust boundary: trusted local operator, no identities/authentication, no real member data, no external dispatch, no production approvals. Local vetting/consent flags model test inputs; not evidence of real consent. M2M adapter only creates a ready planning record and cannot start or finish work. No release, money movement, external integration or real invitation.
Outstanding: governance review, independent tests, authentication, privacy review, capacity release lifecycle, actual authorized integration, UI and real-world validation. Proposed chapter mapping 11 (technical) and 15 (social responsibility), not book changes.

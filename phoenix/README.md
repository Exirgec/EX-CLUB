# EX Phoenix

Open-source continuity engine for EX Club. Development branch; not a production release.

## Design
Python standard library and SQLite durable queue. Stable task IDs, atomic claims, bounded retries, expiring leases, evidence receipts and explicit human approval gates. No mandatory paid APIs or hosting. External adapters must be optional and authorized. Never retry irreversible external effects without idempotency or reconciliation.

## Acceptance
Test restart recovery, concurrent claims, duplicate submission, retry exhaustion, approval gates and evidence integrity. Independent review before merging or deployment. Existing EX Club release HOLD remains in force.

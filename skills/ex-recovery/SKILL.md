---
name: ex-recovery
description: Inspect interrupted EX CLUB missions, recover the latest verified state, and identify a safe next action without duplicate execution or fabricated receipts. Use for EX Officer recovery, Phoenix SQLite queue inspection, RELAY-001, and host restart troubleshooting.
---

# EX Recovery

Use the current authorized EX CLUB checkout on `ex-phoenix` and the existing mission ID. Do not create an agent identity, new queue, or new mission solely to make recovery appear successful.

1. Identify the last verified branch commit, authorized database path, mission ID, and any HOLD. If access is absent, report the exact blocker; do not simulate access.
2. Inspect the existing queue without changing it:

   ```sh
   python3 -m runtime.recovery_status --db /authorized/path/queue.sqlite --mission-id MISSION_ID
   ```

3. Follow the reported next action:
   - `PRESERVE_COMPLETED`: preserve the result; verify the real receipt, do not replay.
   - `HOLD` or `WAIT_ACTIVE_LEASE`: stop or wait; do not bypass approval.
   - `EXISTING_RECOVERY_ELIGIBLE`: only the existing authorized runtime may recover a registered pure handler, bounded by retry limits.
   - `READY_FOR_AUTHORIZED_WORKER`: let the existing worker claim the task with its actual identity.
   - All other results: reconcile evidence or access; never replay uncertain external side effects.
4. For RELAY-001, read the committed mission and receipts from the specified branch. Use `runtime.relay_verify.verify` on exact committed bytes and the real step-1 commit. A structural pass is not proof of distinct agents, scheduler wakeup, the start gate, cost, or independent audit. Respect the mission's start gate and do not fabricate receipts.
5. Return the mission ID, branch commit, observed state, actual newly produced evidence (or zero), blocker and next authorized action. Preserve public/private boundaries. Groki's independent audit and Gogoli's actual record are separate gates.

Use the existing free sandbox tools. No new purchase, production deployment, main-branch write, fabricated identity, or unauthorized publication. This portable skill gives operating instructions; importing it into a particular agent environment does not itself grant access or start a scheduler.

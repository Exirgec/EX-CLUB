# EX PILOT source and evidence lock

Extends existing Pilot with read-only `Pilot.answer(tenant, topic)`.
Issue #23; no new parallel registry. Its trusted host provides a scoped
registry reader, not the model or a prompt string. Without an explicit
reader the call fails closed. A structured authoritative answer is returned
only if the source is complete, current, approved, in tenant/topic scope,
verified at clause level and permitted for disclosure. Two fresh reads must
agree; source changes and failures suppress the value. The domain count
is computed from the approved complete list, never a hardcoded count.
Evidence status is recorded in existing EX Box before returning a value.
No raw source text is included in the audit event.

The reader contract returns a dictionary with reachable, tenant, topic,
complete, conflict, status, registry_revision, directive_id,
directive_revision, original_text, source_id, source_revision, clause,
amendments_complete, verified_clause, can_disclose, value. The host must
independently verify those fields against its authenticated registry,
including full original directive and relevant amendments, authority,
current revisions and exact clause-to-value evidence. The adapter must
never accept model-produced receipt flags or stale cached data. Reads
must be scoped to the authenticated tenant and user. A production connector
must enforce source ACLs and signed/verifiable read receipts and maintain
audit access controls; the candidate trusts the host callback.

This is a read-only boundary, not an automatic solution for every free-text
AI response. No changes to the existing mission approval path, scheduled
review, external agent runtime or proprietary chat UI. The host must route
all registry-dependent answers through the boundary and prevent direct
bypass before operational release. Two reads do not provide an atomic
transaction with an external registry after returning a result. No new
subscriptions or deployment. No internal documents or production data
are committed. Test fixtures are synthetic. Further action-gate and
independent review remain required; HOLD remains in effect.

Run: python -m unittest -v pilot.test_source_lock pilot.test_gate phoenix.test_engine

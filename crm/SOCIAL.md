# EX SOCIAL v0.1.0 — candidate / HOLD

Part of EX CRM / EX PR, existing issue #22; no new CRM or independent database.
MIT license (repository LICENSE). Original implementation based on public
capability descriptions at https://thesocial99.com/smm, not copied assets/code.

## Run
Python 3, standard library, no account or subscription:

    python -m crm.social
    python -m unittest -v crm.test_social

The demo uses in-memory SQLite, existing CRM/Marketing and Guard.
Features: three sample captions from fixed synthetic templates; channel/topic
drafts; separate review permission; request revisions and reject stale versions;
approved-only calendar planning with UTC conversion; anonymous feedback category
counts and improvement suggestions; campaign dashboard as JSON; tenant-scoped
queries. Publication is always blocked. No messaging, API tokens, customer
information, AI generation, or external service. No actual scheduled delivery.

Audience: salons, cafes, retail, independent consultants, and small service
businesses. This is an engine and CLI demonstration, not a graphical app.
The next candidate may add an accessible UI, authenticated approval identities,
atomic guard authorization, durable audit and consent, configurable brand
workflows, feedback import and reviewed platform adapters.
Real data, live account connections and production deployment remain HOLD.
The three sample texts are illustrative, not personalized content.

## Candidate acceptance
Local synthetic tests cover three samples, approval and role checks, revisions,
timezone handling, duplicate IDs, tenant isolation, feedback aggregation,
invalid data, hard publication block and Guard stop. Existing production
governance and main branch are unchanged. No independent audit is claimed.

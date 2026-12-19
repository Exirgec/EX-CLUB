# EX CRM / PR — beauty marketing candidate (EXIR-EXBEAUTY-CLINIMEDIA-001)

Extends issue #22 and its Propaganda benchmark, not a new CRM or external service.
First-customer scenario: EXIR.BEAUTY, synthetic tenants DEMO-A and DEMO-B.
Benchmark: https://www.clinimedia.ca/services (public capability descriptions,
not copied designs or code).

## Inventory and gap analysis

Reviewed all 14 branch trees and relevant implementations as of 2026-12-18.
Base: feature/ex-erp-beauty-mvp @ 0eb2bb56a57fadb1e8c482a8a3f8a63ea2537077.
The base already includes CRM contacts/interactions, POS/ERP, Guard, M2M Board,
Box and Pilot. EX DESIGN's independent feature branch has brand tokens, accessible
components and read-only MCP; do not duplicate them. The independent EX M2M
first-customer branch is a separate queue integration; no cross-branch merge here.

| Benchmark capability | Reuse | New sandbox coverage | Remaining |
|---|---|---|---|
| Google/Meta ads and reporting | CRM, POS/ERP | simulated campaign, explicit attribution, spend, bookings, net sales after refunds, ROAS | live provider connectors, causal analysis |
| Media days and social | M2M, Box, EX DESIGN | draft asset types, subject consent, task evidence | scheduling, actual media production/publishing |
| Website and local/AI search | EX DESIGN, EX Fish | website/profile draft tasks, SEO campaign category | approved website integration, search audits, actual optimization |
| Reviews and profile management | CRM/PR | consent-gated reply draft metadata | live review/profile connector, moderation |
| Email and SMS automation | CRM, Guard | purpose-specific opt-in, withdrawal, preview only | actual delivery, authenticated authorization, unsubscribe synchronization |
| Central communications, chatbot/forms, call tracking | CRM, M2M, EX API | contact, qualification and booking; chatbot/form draft category | actual conversation UI, call analytics, integrations |

## Run locally (Python standard library only)

    python -m unittest -v crm.test_beauty_marketing pos.test_store erp.test_beauty_bridge

Synthetic scenario: 500 simulated CAD cents in campaign, 2,000 cents sale,
1,000 cents refund; 1,000 cents net revenue, 500 cents per booked consultation,
ROAS 2.0. Bookings are not attendance. Explicit sale links are not proof of
causality; ROAS is not profit. Undefined ratios return null. No funds spent.

This extension adds CRM-related tables in the same local CRM database; it reuses
the existing contact table, Guard policy, Board, Box and POS receipt interface.
A trusted local host supplies actor labels. No direct access to underlying
database by untrusted users is supported. Use disposable databases. No real
patient/contact information, media content, advertising, credentials or network
calls. No production entitlement, comprehensive privacy/legal compliance,
secure authentication, concurrency guarantee, real audit trail, or independent
agent verification is claimed. Consent state is current-state only, not legal
consent evidence. Export and deletion cover this extension and linked CRM
contact/interactions; separate finance and Box/Board stores are not erased.
Asset and messaging functions return draft/preview metadata, not content or
publication. A future host must authenticate actors, implement a persistent
consent/audit history, tenant-secure storage, actual appointment scheduling and
legal review before real-data use. Keep HOLD: no merge or deployment without
governance approval. No subscription or paid service required.

Audience: beauty salons, spas, independent beauty professionals and (only
after sector-specific compliance review) clinics. Mentor: https://exir.fun/exmentor

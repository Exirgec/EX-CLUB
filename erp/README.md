# EX ERP v0.1.0 — EXIR.BEAUTY candidate

Mission EXIR-ERP-PRIORITY-001. MIT, original integration; synthetic local sandbox only.
The existing Ledger, POS, Supply, Operations, CRM and Commerce modules remain intact.
This candidate extends the existing commerce branch, not main, so no duplicated modules.

## Run
From the repository root, with Python 3.12 and its standard library:
```sh
python -m unittest -v erp.test_beauty_bridge pos.test_store commerce.test_quote supply.test_store business.test_operations tests.test_business
```
The Beauty test represents a synthetic beauty product, two PODs, purchasing/receipt,
sale, partial and full refund, inventory, tax, journal balance, replay and restart.
No actual website, payment, consumer account or financial system is connected.
Use a fresh disposable POS database and dedicated ledger database per source/POD;
do not combine with aggregate POS reports or Commerce quote postings. Stop POS writers
during reconciliation. No concurrent-source consistency or production security is claimed.

## Benchmark and reuse decision (provisional)
Priority: finance, purchasing, inventory, sales and reporting are functional benchmarks,
not copied implementation: https://www.priority-software.com/erp/supply-chain-management/
and https://www.priority-software.com/resources/scalable-cloud-erp/
ERPNext is GPL-3.0 (https://github.com/frappe/erpnext), Frappe Framework MIT
(https://github.com/frappe/frappe). ERPNext offers much more than our toy ledger.
Prefer evaluating a self-hosted, version-pinned ERPNext instance for production
rather than implementing full GL, tax, valuation, procurement, multi-company,
permissions, payroll and reporting again. Infrastructure and maintenance may cost money;
no subscription was bought. No ERPNext code incorporated in this MIT module.
The candidate creates offline Journal Entry-shaped payloads (no credentials, no submit).
They are not a verified Frappe integration: posting date, base currency, company chart,
account types, required dimensions, permissions and deduplication must be validated
on an authorized isolated test instance before any integration. Do not import both
POS sales invoices and their cash journals: choose a single authoritative posting route.
The reverse flow, bank/payment reconciliation, purchase accounting, COGS/valuation,
service bookings, company isolation/RBAC, audit retention, backup/restore and real
tax rules are not implemented. Do not use this sandbox for statutory accounts.
CRM stays in Pop Club. EXIR.WORLD owns ERP; EXIR.BEAUTY is only the synthetic pilot.
Governance: independent audit and four-role approval before merge or production.

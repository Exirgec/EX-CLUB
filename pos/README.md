# EX POS v0.1.0 — synthetic sandbox (MIT)

Original command-line implementation of general retail workflows inspired by
[Lightspeed Retail](https://www.lightspeedhq.com/pc/retail-hp20/); no vendor code,
assets, subscription, network service, or external dependency. Python 3.10+.

From repository root:

    python -m pos demo
    python -m unittest pos.test_store business.test_operations -v

For separate cashier commands, choose a fresh disposable database outside the repo:

    python -m pos --db /tmp/ex-pos-demo.sqlite seed
    python -m pos --db /tmp/ex-pos-demo.sqlite sell DEMO-S1 DEMO-A '{"DEMO-SOAP":2}'
    python -m pos --db /tmp/ex-pos-demo.sqlite refund DEMO-R1 DEMO-S1 '{"DEMO-SOAP":1}'
    python -m pos --db /tmp/ex-pos-demo.sqlite receipt DEMO-S1
    python -m pos --db /tmp/ex-pos-demo.sqlite stock DEMO-A DEMO-SOAP
    python -m pos --db /tmp/ex-pos-demo.sqlite report DEMO-A

Use existing business.operations product catalog and supply.store POD and stock
tables, not a new inventory. POS events and lines are distinct from legacy
business.sales; do not record the same sale in both. SQLite BEGIN IMMEDIATE
makes stock and sale/refund changes atomic. Duplicate event keys are rejected
without a second posting. Refunds restore sale-POD stock and reverse original
price and cumulative tax, including rounding. Receipts use integer CAD cents.
ERP preview is a balanced aggregate, not an automated ledger posting; tests
exercise the existing ERP Ledger. No CRM data is collected.

The two demo items are assumed standard-rated in Ontario (13% HST).
Source: [CRA GST/HST rates](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/charge-collect-which-rate/calculator.html).
Tax basis points are configurable per SKU for simulation only; not a complete
Canadian tax engine. No real payment flows, payment details, fiscal invoice,
tax filing, discount, non-restockable return, authentication, encrypted storage,
tamper-proof audit, multi-terminal server, or production deployment.
Operator must keep the database disposable and outside Git. DEMO identifiers
are a guardrail, not authentication or a privacy boundary.

Governance: synthetic development only; production, real data and payments,
tax configuration approval, merge and deployment remain HOLD pending the
required four approvals and independent review. No paid services authorized.

فارسی: صندوق آزمایشی مستقل با کالا و انبار موجود، فروش چند قلم، مالیات
نمونه انتاریو، مرجوعی جزئی، رسید، گزارش شعبه و پیش‌نمایش سند حسابداری.
بدون پرداخت واقعی و بدون اشتراک؛ نصب تولیدی و ادغام منوط به مصوبه چهار رکن
و ممیزی مستقل است.

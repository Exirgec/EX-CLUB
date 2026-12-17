# EX HRM v0.1.0 — synthetic prototype

MIT, inherited from EX CLUB. Independent implementation inspired by general HR
workflows (people, onboarding, time, compensation estimates) described by
[Deel](https://www.deel.com/inbound-general/). No Deel code or assets used.

EN: Run from repository root with Python 3.10+:

    python -m hrm.store
    python -m unittest hrm.test_store -v

No dependencies, network calls, API keys, or subscription. The sample uses an
in-memory SQLite database. The Python HRM class also accepts a local file path;
keep it outside the repository. Reuses business.operations.Operations staff
table and guard.policy.Guard. Four distinct **simulated** role votes and no veto
are required before activation. No actual governance approval is inferred.
The operator can propose synthetic member categories, skill and club, log time,
and retrieve an aggregate gross estimate in CAD cents. Audit events and
idempotent keys are kept locally. Test data uses DEMO identifiers only.

The trusted local Python caller supplies a role, not authenticated identity;
the demo guard is not a production security boundary. No real HR data, legal
contracts, payroll, hiring decisions, withholding, employer-of-record,
payments, public dashboard or automated performance decisions. No encryption
or tamper-proof audit, external integration or production deployment is claimed.
Only synthetic test data is authorized. Actual deployment is HOLD pending
four-governance approval, independent audit, real identity/access controls,
privacy security, and appropriate payroll/legal validation.

FA: نمونه آزمایشی مستقل و متن‌باز؛ پذیرش اعضای ساختگی، مهارت و باشگاه،
چهار رأی شبیه‌سازی‌شده، منع فعال‌سازی در صورت وتو، ثبت زمان و برآورد ناخالص
آزمایشی. بدون اتصال شبکه یا اشتراک، بدون داده واقعی، قرارداد یا پرداخت واقعی.
استقرار تولیدی در انتظار ممیزی و تصویب چهار رکن است.

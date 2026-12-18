# Contributing independent tests to EX CLUB

EXIR welcomes voluntary, reproducible testing of its open-source EX CLUB modules. Test code and actual redacted results, including failures, should be publicly inspectable. No membership, fee, private credential, or direct repository write access is required to propose a contribution.

## Run and publish

1. Fork [EX CLUB](https://github.com/Exirgec/EX-CLUB), inspect the relevant module branch, and record the exact commit SHA tested. EX POPS is currently on `candidate/gec-gateway-readiness`.
2. Review the test code before executing. Use a disposable environment, synthetic data, no production secrets, and no paid services. For EX POPS, run `python3 -m unittest pops.test_admission -v` from the repository root. Other modules have their own tests and documentation.
3. Record the exact command, commit SHA, language/runtime version, OS, actual exit code, test counts, and relevant redacted output. Include failures, skipped tests, reproduction steps and limitations; distinguish your observations from expected outcomes.
4. Publish voluntarily by opening a [GitHub issue](https://github.com/Exirgec/EX-CLUB/issues) or a fork pull request targeting the relevant candidate branch. Put new tests alongside their module; for EX POPS, put local test receipts in `missions/EXIR-EXPOPS-001/tests/` with a unique date and author-chosen identifier. Never overwrite another person's receipt.
5. Mark self-reported local results as such. Maintainers may reproduce against the recorded commit and attach independent evidence. CI results are separate; no result alone proves a live integration, admission or production readiness.

Do not share API keys, private identities, personal or company data, proprietary material, system paths containing user information, or unredacted logs. Report security-sensitive findings privately to an authorized maintainer instead of posting exploit details publicly. Contributions do not grant merge, deployment, admission or spending authority. Existing license and governance apply; use synthetic data and your own original contributions.

## قالب فارسی ثبت آزمون مستقل

- ماژول و شناسه کامیت دقیق:
- نسخه زبان، محیط آزمایش و دستور اجرا:
- نتیجه واقعی، کد خروج، تعداد موفق/ناموفق/ردشده:
- خروجی پالایش‌شده، روش بازتولید و محدودیت‌ها:
- نوع شاهد: آزمون محلی خوداظهاری / نتیجه CI / بازآزمایی مستقل (با لینک):

آزمایش‌کننده داوطلب می‌تواند با Issue یا Fork و Pull Request مشارکت کند؛ نیازی به دسترسی نوشتن مستقیم نیست. اطلاعات محرمانه را منتشر نکنید. نتیجه ناموفق نیز ارزش علمی دارد و باید صادقانه گزارش شود.

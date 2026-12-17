# EX Fish

Independent open-source browser automation adapter for EX Club and EX Phoenix. Not affiliated with TinyFish. No mandatory paid service.

Development plan: Python and Playwright with locally installed Chromium; isolated browser contexts; explicit allowed origins; bounded timeouts; structured receipts; no credential collection, CAPTCHA bypass, or unauthorized access. Read-only navigation first. Form submissions and other consequential actions require separate authorization. Browser sessions and private data must not enter public repository or CI logs.

Integrate via a registered Phoenix handler only after tests. Public CI may use synthetic pages; live authenticated sessions require a user-authorized runtime. Existing production HOLD remains.

# EX Fish

Independent open-source browser automation adapter for EX Club and EX Phoenix. Not affiliated with TinyFish. No mandatory paid service.

Development plan: Python and Playwright with locally installed Chromium; isolated browser contexts; explicit allowed origins; bounded timeouts; structured receipts; no credential collection, CAPTCHA bypass, or unauthorized access. Read-only navigation first. Form submissions and other consequential actions require separate authorization. Browser sessions and private data must not enter public repository or CI logs.

Integrate via a registered Phoenix handler only after tests. Public CI may use synthetic pages; live authenticated sessions require a user-authorized runtime. Existing production HOLD remains.

## Local execution

```sh
python3 -m pip install playwright==1.51.0
python3 -m playwright install chromium
python3 -m fish https://example.com --allow-origin https://example.com
python3 -m unittest discover -s fish -p 'test_*.py' -v
```

The CLI emits HTTP status, character count and SHA-256 of the extracted text, not the text itself. A non-2xx response fails. Use only public, explicitly authorized origins. This is a local smoke test, not proof of an always-on worker or production approval.

## Shared EX Club interface

Every EX module can import `fish.__main__.execute(url, allowed_origins)` in a local Python runtime after installing Playwright and Chromium. Supply an operator-approved public HTTPS origin; never pass credentials. The function returns a status, character count and content hash. For a real browser smoke test through the Phoenix queue, run `python3 -m fish.pool`. This uses an isolated temporary queue, not the production worker. The public development branch is available without a paid Fish subscription. Production HOLD remains unchanged.

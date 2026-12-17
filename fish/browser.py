"""Read-only browser adapter. Install Playwright and Chromium separately."""
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

def origin(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        raise ValueError("HTTPS origin required")
    return (p.scheme, p.hostname.lower(), p.port or 443)

def read_page(url, allowed_origins, timeout_ms=15000):
    allowed = {origin(x) for x in allowed_origins}
    if origin(url) not in allowed:
        raise PermissionError("Origin not authorized")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            ctx = browser.new_context(service_workers="block", accept_downloads=False)
            def guard(route):
                try:
                    permitted = origin(route.request.url) in allowed and route.request.method in ("GET", "HEAD")
                except ValueError:
                    permitted = False
                if permitted:
                    route.continue_()
                else:
                    route.abort()
            ctx.route("**/*", guard)
            page = ctx.new_page()
            response = page.goto(url, wait_until="domcontentloaded", timeout=min(max(timeout_ms,1000),30000))
            if origin(page.url) not in allowed:
                raise PermissionError("Redirect outside allowed origins")
            return {"url": page.url, "status": response.status if response else None,
                    "title": page.title(), "text": page.locator("body").inner_text(timeout=5000)[:20000]}
        finally:
            browser.close()

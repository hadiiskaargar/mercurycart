# Robust Playwright fetch:
# - Use 'domcontentloaded' instead of 'load' to avoid long-lived connections
# - Wait explicitly for a results selector
# - Retry with/without asset blocking
# - Return container innerHTML (cleaner) or full content as fallback

from typing import Optional
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

DEFAULT_TIMEOUT_MS = 45000

def _make_context(pw, user_agent: Optional[str]):
    return pw.chromium.launch(headless=True).new_context(
        user_agent=user_agent or (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        locale="en-US",
        viewport={"width": 1366, "height": 900},
        extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
    )

def _maybe_accept_consent(page):
    # Try a few common accept buttons; ignore failures
    for sel in [
        "button:has-text('Accept all')",
        "button:has-text('Accept All')",
        "button:has-text('I agree')",
        "button[aria-label*='Accept']",
        "#gdpr-banner-accept",
    ]:
        try:
            page.locator(sel).first.click(timeout=1500)
            break
        except Exception:
            pass

def _goto_and_wait(page, url: str, timeout_ms: int, result_selector: str):
    # Faster initial nav: domcontentloaded; then wait for result selector
    page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
    _maybe_accept_consent(page)
    try:
        page.wait_for_selector(result_selector, timeout=timeout_ms)
    except PWTimeout:
        # Give it a little extra time, then continue anyway
        page.wait_for_timeout(1500)

def get_rendered_html(
    url: str,
    user_agent: Optional[str] = None,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
    result_selector: str = "#srp-river-results, li.s-card, li.s-item",
    return_container_only: bool = True,
    screenshot_path: Optional[str] = None,
    block_assets_first_try: bool = False,
    retries: int = 2,
) -> str:
    """
    Try up to `retries` attempts:
      1) optional asset-blocking
      2) plain (no blocking)
    Return innerHTML of results container if available, else full page content.
    """
    with sync_playwright() as pw:
        # Attempt loop with two modes
        modes = []
        if block_assets_first_try:
            modes.append(True)
        modes.append(False)

        last_html = ""
        for attempt in range(min(retries, len(modes))):
            block_assets = modes[attempt]
            browser = pw.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=user_agent or (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/125.0.0.0 Safari/537.36"
                ),
                locale="en-US",
                viewport={"width": 1366, "height": 900},
                extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
            )

            if block_assets:
                def _route(route):
                    r = route.request
                    if r.resource_type in ("font", "media"):
                        return route.abort()
                    return route.continue_()
                context.route("**/*", _route)

            page = context.new_page()
            try:
                _goto_and_wait(page, url, timeout_ms, result_selector)
                if screenshot_path:
                    try:
                        page.screenshot(path=screenshot_path, full_page=True)
                    except Exception:
                        pass

                # Try container inner HTMLs in priority order
                for sel in ["#srp-river-results", "li.s-card", "li.s-item"]:
                    try:
                        loc = page.locator(sel).first
                        if loc.count() > 0:
                            html = loc.inner_html()
                            if html and html.strip():
                                context.close(); browser.close()
                                return html
                    except Exception:
                        pass

                last_html = page.content()
            finally:
                context.close()
                browser.close()

        # Fallback to last captured full content
        return last_html or ""

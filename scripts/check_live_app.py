"""Open the live demo app as a visitor would, wake it if it is asleep, check it.

Streamlit Community Cloud puts an app to sleep after 12 hours without a
visitor, and a plain web request does not count as one - it takes a real
browser. .github/workflows/keep_awake.yml runs this every 6 hours with a
headless browser. The check passes only if the page shows the headline and
the score of the example loan (618), so it also catches a broken deploy. A
failed check fails the workflow, and GitHub emails the repo owner.

Usage:  python scripts/check_live_app.py https://<app>.streamlit.app
"""

from __future__ import annotations

import argparse
import logging
import sys
import time

from playwright.sync_api import Page, sync_playwright

WAKE_BUTTON = "Yes, get this app back up!"
MUST_SHOW = ("Will this mortgage default", "618")  # headline, example loan's score
SCREENSHOT = "live_app_check.png"

log = logging.getLogger(__name__)


def page_text(page: Page) -> str:
    """Visible text of the page and every frame (Streamlit runs in an iframe)."""
    parts = []
    for frame in page.frames:
        try:
            parts.append(frame.locator("body").inner_text(timeout=2_000))
        except Exception:  # a frame still loading has no body yet
            continue
    return "\n".join(parts)


def wake_if_asleep(page: Page) -> bool:
    """Click the wake button if the sleep screen is showing."""
    button = page.get_by_role("button", name=WAKE_BUTTON)
    if button.count():
        button.first.click()
        return True
    return False


def check(url: str, wait_seconds: int) -> bool:
    """True once the app shows its headline and score, within the wait."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        woken = False
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            if wake_if_asleep(page):
                woken = True
                log.info("app was asleep - wake button clicked")
            if all(text in page_text(page) for text in MUST_SHOW):
                log.info("app is up and scoring (woken this run: %s)", woken)
                browser.close()
                return True
            page.wait_for_timeout(5_000)
        page.screenshot(path=SCREENSHOT, full_page=True)
        log.error("app did not show %s within %d s", MUST_SHOW, wait_seconds)
        browser.close()
        return False


def main(argv: list[str] | None = None) -> int:
    """0 if the app is up and scoring, 1 if not."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s"
    )
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="the app's address on streamlit.app")
    parser.add_argument("--wait", type=int, default=240, help="seconds to wait")
    args = parser.parse_args(argv)
    try:
        return 0 if check(args.url, args.wait) else 1
    except Exception:
        log.exception("check failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

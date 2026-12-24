"""Optional end-to-end checks against an already running local server."""

import csv
import io
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

url = os.getenv("APP_URL", "http://127.0.0.1:8512")
with sync_playwright() as pl:
    browser = pl.chromium.launch(executable_path=os.getenv("CHROME_PATH"))
    page = browser.new_page(
        viewport={"width": 1440, "height": 960}, accept_downloads=True
    )
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(20000)
    page.goto(url)

    def screenshot(name):
        page.wait_for_timeout(650)
        if os.getenv("CAPTURE"):
            page.screenshot(path=os.environ["CAPTURE"] + "/" + name + ".png")
        assert not page.locator('[data-testid="stException"]').count()
        print("OK", name, flush=True)

    def nav(i, text):
        page.locator(f".st-key-nav{i} button").click()
        page.get_by_text(text, exact=False).first.wait_for()

    def download(label):
        with page.expect_download() as pending:
            page.get_by_text(label, exact=True).first.click()
        d = pending.value
        assert not d.failure()
        return Path(d.path()).read_bytes()

    page.locator(".js-plotly-plot").nth(1).wait_for()
    screenshot("overview")
    nav(1, "Median remaining time")
    page.locator(".js-plotly-plot").first.wait_for()
    screenshot("predict")
    field = page.get_by_role("spinbutton").first
    field.fill("820")
    field.press("Enter")
    page.get_by_text("No supported future days", exact=False).first.wait_for()
    screenshot("unsupported")
    nav(2, "Prepare your file")
    raw = download("Download synthetic example")
    assert len(raw.splitlines()) == 9
    assert len(download("Download supported profiles").splitlines()) > 10
    page.locator("input[type=file]").first.set_input_files(
        dict(name="input.csv", mimeType="text/csv", buffer=raw + b"BAD,30,,1,0,10\n")
    )
    page.get_by_text("Download ranked report", exact=True).first.wait_for()
    rows = list(
        csv.DictReader(
            io.StringIO(download("Download ranked report").decode("utf-8-sig"))
        )
    )
    assert (
        len(rows) == 9
        and rows[-1]["status"] == "Invalid"
        and rows[0]["priority"] == "1"
    )
    screenshot("bulk")
    nav(3, "Compare by")
    page.get_by_text("Plan duration", exact=True).first.click()
    page.get_by_text("Show pointwise", exact=False).first.click()
    screenshot("survival")
    nav(4, "Evaluation sample")
    page.get_by_text("Test · day 90", exact=True).first.click()
    page.get_by_text("Calibration horizon in days", exact=True).first.wait_for()
    screenshot("performance")
    nav(5, "What is the prediction?")
    screenshot("about")
    nav(0, "Retention priorities")
    page.set_viewport_size({"width": 390, "height": 850})
    page.reload()
    page.locator(".js-plotly-plot").nth(1).wait_for()
    screenshot("mobile")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert not errors, errors
    browser.close()

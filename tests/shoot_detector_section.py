"""Capture the detector-validation section (real Chromium, viewport shot after scroll)."""
from playwright.sync_api import sync_playwright

OUT = "/home/user01/Project/dsde-project-2026/data/dash_shots"
URL = "http://localhost:8533"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1400})
    pg.goto(URL, wait_until="networkidle", timeout=90000)
    pg.wait_for_timeout(9000)
    pg.get_by_test_id("stRadioGroup").get_by_text("Data Quality & Rainfall", exact=True).click()
    pg.wait_for_timeout(8000)
    h = pg.get_by_text("Detector validation — 100-frame blind check")
    h.scroll_into_view_if_needed()
    pg.wait_for_timeout(5000)
    pg.screenshot(path=f"{OUT}/detector_eval_section.png")
    print("ok", pg.title())
    b.close()

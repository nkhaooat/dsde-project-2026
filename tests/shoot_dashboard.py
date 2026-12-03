"""Screenshot each dashboard page with real Chromium (local Playwright)."""
import sys

from playwright.sync_api import sync_playwright

OUT = "/home/user01/Project/dsde-project-2026/data/dash_shots"
import os
os.makedirs(OUT, exist_ok=True)
URL = "http://localhost:8533"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1000})
    pg.goto(URL, wait_until="networkidle", timeout=90000)
    pg.wait_for_timeout(9000)
    pg.screenshot(path=f"{OUT}/p1_explorer.png", full_page=True)
    print("p1 ok", pg.title())

    # page 2
    pg.get_by_test_id("stRadioGroup").get_by_text("Pattern Discovery", exact=True).click()
    pg.wait_for_timeout(7000)
    pg.screenshot(path=f"{OUT}/p2_patterns.png", full_page=True)
    print("p2 ok")

    # page 3
    pg.get_by_test_id("stRadioGroup").get_by_text("Data Quality & Rainfall", exact=True).click()
    pg.wait_for_timeout(7000)
    pg.screenshot(path=f"{OUT}/p3_quality.png", full_page=True)
    print("p3 ok")

    # back to page 1 and open a camera frame
    pg.get_by_test_id("stRadioGroup").get_by_text("Traffic Explorer", exact=True).click()
    pg.wait_for_timeout(6000)
    pg.screenshot(path=f"{OUT}/p1b_explorer_detail.png", full_page=True)
    b.close()
print("screenshots in", OUT)

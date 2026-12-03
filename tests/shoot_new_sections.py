"""Capture the new external-data sections (scrolled element shots, no lazy-render clip)."""
from playwright.sync_api import sync_playwright

OUT = "/home/user01/Project/dsde-project-2026/data/dash_shots"
URL = "http://localhost:8533"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1000})
    pg.goto(URL, wait_until="networkidle", timeout=90000)
    pg.wait_for_timeout(9000)

    # page 1: calendar caption under the date slider (default page)
    pg.get_by_text("School: Patana in term", exact=False).wait_for(timeout=30000)
    pg.screenshot(path=f"{OUT}/new_calendar_caption.png")
    print("p1 caption ok")

    # page 2: external validation section
    pg.get_by_test_id("stRadioGroup").get_by_text("Pattern Discovery", exact=True).click()
    pg.wait_for_timeout(7000)
    h = pg.get_by_text("External validation — Longdo citywide congestion index")
    h.scroll_into_view_if_needed()
    pg.wait_for_timeout(4000)
    pg.screenshot(path=f"{OUT}/new_longdo_validation.png")
    print("p2 longdo ok")

    # page 3: flood & citizen-report context
    pg.get_by_test_id("stRadioGroup").get_by_text("Data Quality & Rainfall", exact=True).click()
    pg.wait_for_timeout(7000)
    h = pg.get_by_text("Flood & citizen-report context (external)")
    h.scroll_into_view_if_needed()
    pg.wait_for_timeout(4000)
    pg.screenshot(path=f"{OUT}/new_flood_context.png")
    print("p3 flood ok")
    b.close()
print("done")

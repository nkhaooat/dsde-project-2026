"""Screenshot the camera-detail region and verify the CCTV frame image actually loads."""
import os

from playwright.sync_api import sync_playwright

OUT = "/home/user01/Project/dsde-project-2026/data/dash_shots"
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1100})
    pg.goto("http://localhost:8533", wait_until="domcontentloaded", timeout=90000)
    pg.wait_for_timeout(12000)
    print("title:", pg.title())
    pg.mouse.wheel(0, 2600)
    pg.wait_for_timeout(6000)
    pg.screenshot(path=f"{OUT}/p1d_camera_full.png")
    info = pg.evaluate("""() => Array.from(document.querySelectorAll('img'))
        .map(i => ({tail: (i.src||'').slice(-30), w: i.naturalWidth, h: i.naturalHeight}))
        .filter(o => o.w > 50)""")
    print("loaded raster images:", len(info))
    for o in info[:8]:
        print("  ", o)
    b.close()

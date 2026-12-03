"""Element-level screenshots: the CCTV frame image and the camera detail chart."""
import os

from playwright.sync_api import sync_playwright

OUT = "/home/user01/Project/dsde-project-2026/data/dash_shots"
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1200})
    pg.goto("http://localhost:8533", wait_until="domcontentloaded", timeout=90000)
    pg.wait_for_timeout(14000)
    imgs = pg.query_selector_all("img")
    big = []
    for i in imgs:
        bb = i.bounding_box()
        if bb and bb["width"] > 100:
            big.append((i, bb))
    print("candidate images:", len(big))
    for idx, (i, bb) in enumerate(big):
        print(idx, "box", {k: round(v) for k, v in bb.items()},
              "natural", i.evaluate("e => [e.naturalWidth, e.naturalHeight]"))
    if big:
        big[-1][0].screenshot(path=f"{OUT}/frame_only.png")
        print("saved frame_only.png")
    b.close()

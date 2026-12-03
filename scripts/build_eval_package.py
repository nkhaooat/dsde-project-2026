#!/usr/bin/env python3
"""Prepare the 100-frame detector eval labeling package.

Creates:
  data/eval_frames/eval_XXX.jpg      100 frames with anonymized names
  data/eval_labeling_sheet.csv       BLIND sheet for annotators (no model counts!)
  data/eval_key.csv                  eval_id -> image/camera/stratum + model counts (scoring only)
  data/eval_LABELING_INSTRUCTIONS.md counting/box rules
  data/eval_contact_sheets/*.png     overview per stratum (orientation only)
  data/eval_cvat/classes.txt         for CVAT/labelImg if box-level P/R is wanted

Blindness rule: annotators must never see detector counts — anchoring would
bias the ground truth. Model numbers live only in eval_key.csv for scoring.
"""
import os
import shutil

import pandas as pd
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
es = pd.read_csv(os.path.join(D, "eval_set.csv"), dtype={"camera_id": str})
es = es.sort_values(["eval_stratum", "camera_id"]).reset_index(drop=True)

outdir = os.path.join(D, "eval_frames")
os.makedirs(outdir, exist_ok=True)
rows, key = [], []
for i, r in es.iterrows():
    eid = f"eval_{i+1:03d}"
    src = r.image_path if os.path.isabs(r.image_path) else os.path.join(ROOT, r.image_path)
    dst = os.path.join(outdir, f"{eid}.jpg")
    shutil.copyfile(src, dst)
    rows.append(dict(eval_id=eid, stratum=r.eval_stratum,
                     n_car_true="", n_bus_true="", n_truck_true="",
                     n_motorcycle_true="", unsure_notes=""))
    key.append(dict(eval_id=eid, stratum=r.eval_stratum, camera_id=r.camera_id,
                    timestamp=r.timestamp, src=r.image_path,
                    m_car=r.n_car, m_bus=r.n_bus, m_truck=r.n_truck,
                    m_motorcycle=r.n_motorcycle, m_vpf=r.vpf_union))
pd.DataFrame(rows).to_csv(os.path.join(D, "eval_labeling_sheet.csv"), index=False)
pd.DataFrame(key).to_csv(os.path.join(D, "eval_key.csv"), index=False)

# contact sheets (orientation for the team, NOT for labeling)
sd = os.path.join(D, "eval_contact_sheets")
os.makedirs(sd, exist_ok=True)
tw, th = 220, 180
for strat, sub in es.groupby("eval_stratum"):
    n = len(sub)
    cols = 5
    rowsn = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rowsn * (th + 16)), "white")
    dr = ImageDraw.Draw(sheet)
    for j, (_, r) in enumerate(sub.iterrows()):
        p = r.image_path if os.path.isabs(r.image_path) else os.path.join(ROOT, r.image_path)
        im = Image.open(p).convert("RGB").resize((tw, th))
        sheet.paste(im, ((j % cols) * tw, (j // cols) * (th + 16)))
        dr.text(((j % cols) * tw + 4, (j // cols) * (th + 16) + th + 2),
                f"eval_{_+1:03d}" if False else f"#{j+1}", fill="black")
    sheet.save(os.path.join(sd, f"{strat}.png"))

with open(os.path.join(D, "eval_cvat_classes.txt"), "w") as f:
    f.write("car\nbus\ntruck\nmotorcycle\n")

open(os.path.join(D, "eval_LABELING_INSTRUCTIONS.md"), "w").write("""# Detector eval labeling — rules (v1, 2026-11-16)

Task: for each of the 100 frames in `data/eval_frames/`, fill `data/eval_labeling_sheet.csv`
count columns (n_*_true). ~1–2 min/frame. Split: 20 frames per teammate.

**Blind rule: do NOT open eval_key.csv — it contains the detector's answers.**

Counting rules (apply consistently; note uncertainty in unsure_notes):
1. Classes: car (incl. pickups, vans, SUVs, taxis), bus (passenger buses/songthaews/
   vans used as public transport -> bus), truck (cargo trucks, 6+ wheels hauling),
   motorcycle (incl. motorbike taxis, scooters; NOT bicycles).
2. Count a vehicle if it is identifiable as the class even partially, EXCEPT: do not
   count vehicles that are >50% outside the frame edge or occluded beyond recognition.
3. Parked/stopped vehicles: COUNT them (we measure occupancy in view).
4. Vehicles in far distance / under ~15 px tall: skip (below detection resolution) —
   note roughly how many skipped.
5. Songthaew (สองแทย/สองแถว) = bus. Red/dark-blue vans used as route vans = bus.
   White passenger van = car. Delivery van (logo/no windows) = truck.
6. Two people on one motorbike = ONE motorcycle.
7. Ambiguous car-vs-truck at distance: prefer car, add to unsure_notes.
8. If the frame is blank/white or unusable: write "UNUSABLE" in notes, skip counts.

Contact sheets in data/eval_contact_sheets/ are for orientation only — label from
the full-res files in eval_frames/.

Consistency check: after ~20 frames each, cross-label 5 shared frames and compare
counts; if >1 vehicle disagreement on >2 frames, discuss and re-align on these rules
before continuing.

Scoring (we run it, not you): count error per class wet-vs-dry; box-level
P/R@IoU0.5 only if we add CVAT box labels later (data/eval_cvat_classes.txt).
""")
print("frames copied:", len(os.listdir(outdir)))
print("sheet:", os.path.join(D, "eval_labeling_sheet.csv"))

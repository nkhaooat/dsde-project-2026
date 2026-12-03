# Detector eval labeling — rules (v1, 2026-11-16)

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
5. Songthaew (สองแถว) = bus. Red/dark-blue vans used as route vans = bus.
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

# Detector evaluation — blind hand labels (100 frames)

Date scored: 2026-12-04. Labels returned at `/home/user01/Documents/eval_package/`
(`eval_labeling_sheet.csv`, 100 rows, all four strata fully filled). Scoring script:
`scripts/score_detector_eval.py`; figures: `scripts/plot_detector_eval.py`.

## What the labels actually are

Presence/absence per class (`true`/`false`), **not counts**. The sheet's column names are
`n_*_true` but every cell is `true`/`false`. So this scores **per-image detection** —
"did the model find this class at all in this frame" — not count error, and not
box-level P/R (no IoU, no box labels). That is a weaker instrument than PLAN §7 assumed;
it cannot produce the count-bias or per-camera ranking numbers, and it cannot detect
over- or under-counting within a class that the model *did* find.

## Headline results (n=25 per stratum, 100 frames)

| class | precision | recall | reading |
|---|---|---|---|
| car | 1.00 | 0.87 | reliable; misses in lowlight (0.78) |
| bus | 0.39 | 0.79 | over-fires: 17 FP vs 11 TP |
| truck | 0.24 | 0.93 | **over-fires badly**: 44 FP vs 14 TP |
| motorcycle | 1.00 | 0.34 | never false-positives, misses 2 of 3 |

## Finding 1 — The false positives are class confusion, not phantom vehicles

Zero frames were labelled empty while the model detected something
(0 of 4 empty-labelled frames got a detection). Every one of the 44 truck
false-positive frames also contains a car according to the labeler
(44/44), and 7 of them contain a bus. The model is calling vans, pickups,
minibuses and sam-lors "truck" — a 4-class COCO-style head has no
vehicle-type refinement for Southeast Asian traffic.

Surplus boxes where the labeler saw no truck: **99 of 142 truck boxes (69.7%)** sit in
frames the labeler judged truck-free. Bus: **19 of 47 boxes (40.4%)**. A frame-level
precision ceiling (all boxes in frames where the class is present ÷ all boxes) gives
truck 0.303 and bus 0.596 — still an overestimate of true precision, since a frame can
contain a real truck *and* several false ones.

Vision cross-check (3 frames, independent of the labeler): eval_080 (labeler saw no truck,
model said 5) — one large cargo truck visible, but its wheels are obscured so 6+ axles
cannot be confirmed; eval_004 (model: 7 cars/5 trucks) — ~25-30 vehicles visible, one
truck-like candidate, not five; eval_041 (model: 9 cars/5 buses/6 trucks) — one
unambiguous box truck, "six genuine cargo trucks is likely an overcount".

## Finding 2 — The "wet" stratum is mostly not visibly wet

This is a **specification problem in our own stratum definition**, not a labeler error.

`build_eval_set.py` line 51: `wet_daylight = day[day.rain_mm > 0]`. Because
`enrich_fact.py` sets `is_rainy = rain_mm > 0` on Open-Meteo hourly values, a
**0.1 mm/hour** grid-cell value qualifies as "wet". 56.7% of all rain>0 rows in the
fact table are ≤0.5 mm/h, and the median wet frame is 0.2 mm/h.

The labeler, looking at the pixels, called **19 of 25 wet-stratum frames "not wet"**
(notes: "Not Wet, still have sunlight", "Clear Sky, No chance for rain", "Not Wet,
checked from road"). Broken down:

| subset | n | labeler says dry |
|---|---|---|
| rain ≤ 0.2 mm/h (trace) | 11 | 8 |
| rain 0.3–0.7 mm/h | 8 | 7 |
| rain ≥ 1.0 mm/h (visible) | 6 | 5 |

Every wet-stratum frame does have rain_mm > 0 in the fact table (25/25), and every
dry-stratum frame has rain_mm = 0 (25/25) — so the join is correct. The disagreement is
purely about **what 0.1–4 mm/h of gridded rainfall looks like on a 352×288 CCTV frame**.

**UPDATE 2026-12-04 — the cause is not resolution, it is geography.** Blocking the
threshold at ≥1 mm/h did not fix it: frames reporting **13.9 mm/h** (heavy rain) show
matte dry asphalt, and a same-camera one-hour comparison (camera 1188, 27 Aug 11:00
rain 0.0 vs 12:00 rain 13.9) is visually indistinguishable. The median camera sits
**3.34 km** from its weather grid-cell centre (p90 4.75 km, max 5.47 km; 79/100 cameras
>2 km away), and a tropical convective cell is 1–3 km across — so the camera is often in
a different rain shaft from the one being measured. Full analysis:
`REPORT_eval_followups.md` §F4. The originally stated "low resolution" explanation was
wrong and is retracted.

Consequence: **the wet-vs-dry detector comparison this eval was designed for cannot be
run.** Not because the frames are too small to see rain, but because we cannot identify
frames for which it was measurably raining at the camera. The rain-sensitivity-of-detector
question in PLAN §2 stays unanswered.

## Finding 3 — The lowlight stratum is defined by clock time, not light

`enrich_fact.py` line 48: `is_lowlight = (hour < 7) | (hour >= 18)`. In Bangkok in
late August, 06:00 is already sunrise and 18:25 still has direct sunlight. The labeler
flagged **7 of 25 lowlight frames** as "Not lowlight" / "sun rise already" /
"still have sunlight". The stratum's hour distribution explains it: 7 frames at hour 06
and 6 at hour 18 — **13 of 25 sit in the ambiguous sunrise/sunset band**, and only 12
are in genuinely dark hours (19:00–20:00). So the "night degradation" numbers in the
pipeline story are partly a clock-time artifact, and a re-stratification by actual sun
times would move 13 frames out of the "night" group.

**RESOLVED 2026-12-04** — re-cut with real civil twilight (sunrise 06:06, sunset 18:30;
`fact_lowlight_sun.parquet`). 3,317 frames (12.4%) were labelled "night" while the sun
was up. Under true darkness the degradation is **worse**, not better: zero-detection
9.3% → 24.1% (was 8.3% → 19.9%), mean confidence 0.556 → 0.522, mean vehicles/frame
7.02 → 3.73. The night-degradation claim survives and was previously understated.
Details: `REPORT_eval_followups.md` §F1.

## What this does and does not invalidate

**Not invalidated — congestion/occupancy (the headline signal).**
`infer.py` counts every kept box regardless of class into `n_total`, and
`vpf_union` is the union area of all kept boxes. A pickup relabelled as truck does not
change either. Class confusion is therefore **orthogonal to the Pattern Discovery
headline**, the archetype clustering, and the rain association. This is the single most
important consequence of this eval: the FP problem is real, but it lives in the vehicle-mix
layer, not the occupancy layer.

**Invalidated / must not be claimed:**
1. Any per-class vehicle-mix statement. "car 126,581 / truck 23,647" in HANDOFF is a
   box-count, and ~70% of those boxes sit in frames with no truck at all. Vehicle mix
   is not reportable.
2. Rain-sensitivity of the detector (the wet stratum is not wet).
3. Detector recall as "high" — car 0.87 and motorcycle 0.34 mean dead-camera/empty-frame
   detection is partly *detection failure*, especially for motorcycles (the Bangkok
   congestion story cares about motorcycles).
4. "Night degradation" as a lighting claim, without re-stratifying by actual daylight.

**Already known and consistent:** camera 939/127 genuine misses, motorcycle
under-counting in dense clusters, 9.2% vs 19.9% zero-detection day/night. This eval
sharpens those into per-class numbers.

## Honest one-liner for the report/slides

> A 100-frame blind check found the detector's occupancy signal reliable (cars: 1.00
> precision, 0.87 recall) but its vehicle-type labels unreliable (trucks: 0.24
> precision; ~70% of truck boxes sit in frames the labeler judged truck-free, arising
> from vans and sam-lors). Because
> occupancy is computed from all boxes regardless of class, class confusion does not
> propagate to the congestion results. The 352×288 frames also mean gridded "rain"
> below ~1 mm/h is not visually verifiable, so we do not claim a wet-vs-dry detector
> effect.

## Artifacts

- `data/detector_eval_confusion.csv` — per class × stratum TP/FP/FN/TN + P/R/F1
- `data/detector_eval_summary.json` — headline numbers
- `data/detector_eval_wetcheck.json` — wet-stratum disagreement counts
- `data/detector_eval_notes.csv` — the 41 labeler notes joined to model counts
- `data/detector_eval_precision_recall.png` — the 2-panel figure
- `data/detector_eval_truck_confusion.png` — surplus trucks vs cars present

## Recommended follow-ups (in cost order)

1. **Re-stratify the wet comparison at ≥1 mm/h** (only 6 frames exist — too few; would
   need a fresh sample drawn at ≥1 mm/h from the fact table, which is free).
2. **Collapse vehicle mix to 2 classes** (2-wheel vs 4+-wheel) for any mix claim —
   that is what the detector can actually support.
3. **Re-draw lowlight by actual sun times** for 25 Aug–1 Sep 2026 (free, Bangkok
   sunrise ≈ 06:07–06:10, sunset ≈ 18:22–18:26 for that week).
4. If box-level P/R is wanted for the paper: CVAT boxes on 30 frames, one afternoon,
   then IoU-based scoring. Not required for the current narrative.

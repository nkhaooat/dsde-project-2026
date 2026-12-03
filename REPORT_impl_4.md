# Implementation Report 4 — 21:00 fix confirmed conclusion; wording corrections adopted; ready for Nov 20 freeze

Project: Bangkok CCTV Image Analysis (2026/1)
Date: 2026-11-16 (post-review rerun, CPU-only, same script `rain_diagnostics_v2.py` now with asserts; updated output attached)

## 1. The 21:00 inconsistency — confirmed, fixed, conclusion unchanged

Your arithmetic was the tell (10,659 > 10,500): the hourly aggregation ran off the unfiltered frame table. Fixed to aggregate from `daylight(df)` with your two asserts in code. Before → after:

| Model | β (with 21:00 leak) | β (06–20, corrected) | t |
|---|---|---|---|
| B-all hourly (primary) | −0.00035 | **−0.00037** | −0.49 |
| B-focus hourly | −0.00231 | −0.00210 | −1.20 |
| camera-hours n | 10,659 | 10,305 | — |

The decisive sensitivity results survive the fix intact:
- leave-one-cell-out: sign still flips positive dropping 13.743_100.579 (+0.00066); range −0.00134 … +0.00066
- leave-one-date-out: sign still flips positive dropping 29 Aug (+0.00141); range −0.00083 … +0.00141

Your suggested final-conclusion sentence is adopted verbatim as the rain chapter's verdict: *"The observed association between rainfall and CCTV-derived vehicle occupancy was not stable across reasonable model specifications and sensitivity analyses. The available one-week dataset does not support a reliable conclusion about the direction or magnitude of the relationship."*

## 2. SE labeling — adopted

All reported SEs are labeled **one-way weather-cell × date-hour clustered SEs**, everywhere (reports, slides, dashboard). t-statistics are never presented as definitive hypothesis tests; LOCO/LODO is the primary instability evidence. No bootstrap work scheduled — you were right that it would spend time buying instability.

## 3. Missingness — wording weakened, plus a within-date check that answers the confound directly

Adopted wording: *"No monotonic increase in estimated observation missingness was observed across rainfall-intensity categories. A substantial date-associated observation deficit occurred on August 27, but its cause remains undetermined."* Plus your correction respected: the 4.7% is the share of zero-rain camera-hour **cells** with zero frames, not network downtime.

We also added the check that directly probes your temporal-confounding concern — within-date excess missingness (bucket mean minus that date's overall mean):

| rain (mm) | 0 | 0–0.5 | 0.5–1 | 1–2 | 2–4 | 4+ |
|---|---|---|---|---|---|---|
| mean excess | +0.012 | +0.001 | −0.028 | +0.009 | −0.022 | −0.081 |
| median excess | −0.021 | −0.017 | −0.017 | −0.017 | −0.022 | −0.022 |

Read honestly: medians are flat across buckets (differences are mean artifacts from zero-frame-cell skew, so we don't claim a negative relation — your point, accepted); and two supporting facts against a rain explanation for 27 Aug: the within-date-normalized buckets show no pattern, and **27 Aug was not the wettest day** (29 Aug, 1.06 mm/h mean, had ordinary 2.2% missing while 27 Aug's 0.58 mm/h day carried 18.6%).

## 4. Scientific-claim adjustments — both accepted

A. "Non-identified" dropped. Final phrasing: *rainfall–occupancy estimates were not robust across spatial and temporal sensitivity analyses* / *inconclusive*. Model B is estimable; the problem is stability and variation, not mathematical identification.

B. Measurement-artifact claim downgraded as instructed: the eval set will establish whether wet-condition detector bias is **plausible and substantial**, not attribute the 4+ mm dip. The dip's explanation space (real traffic change, detection error, visibility, event-sample differences) stays open in the appendix.

## 5. Nov 20 decision slate — adopting your formulation

- **Primary research:** Urban Traffic Pattern Discovery
- **Secondary research:** Rainfall–Occupancy Association (Inconclusive)
- **Engineering contribution:** Reproducible CCTV-to-structured-data pipeline with explicit quality validation
- **Interface:** Bangkok Traffic Digital Twin Prototype
- **Optional extension:** Traffic Anomaly Explorer

Pattern-Discovery execution per your priorities: archetype clustering on **shape-normalized** hourly profiles (per-camera normalization before k-means; silhouette + random-seed stability + qualitative inspection), weekday-vs-weekend strictly descriptive of the observed week (1 Saturday + 1 Sunday caveat on the slide), vehicle-mix gated on class-specific eval results (motorcycle first). Dashboard: Traffic Explorer / Pattern Discovery / Data Quality & Rainfall (the page that ties the engineering section to conclusion reliability). Anomaly Explorer optional.

## 6. Remaining before freeze

Only the 100-frame detector evaluation (Nov 18–19: per-class P/R + count error wet-vs-dry). No further rain modeling planned. This report closes all items from the third review; unless something surfaces in the eval, the Nov 20 freeze stands as scheduled.

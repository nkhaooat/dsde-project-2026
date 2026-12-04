# Follow-ups from the 2026-12-04 detector eval

Three requested follow-ups (F1 lowlight, F2 vehicle mix, F3 wet sample) plus one that
the F3 work forced (**F4: the weather join is geographically much weaker than assumed**).
Scripts: `scripts/followups_eval.py`, `scripts/cell_distance_audit.py`.

---

## F4 (found while doing F3) — the rain variable does not describe the street

This is the most important result here and it **retracts my earlier explanation**.

The first read on "19/25 wet frames look dry" was *image resolution*: 352×288 cannot
show drizzle. That explanation is **wrong**. Testing the extreme case kills it:

| frame | rain_mm/h | looks wet? |
|---|---|---|
| 1188 27 Aug 12:00 | **13.9** | no — matte grey asphalt |
| 1188 27 Aug 12:30 | **13.9** | no |
| 572 27 Aug 12:35 | **13.9** | no |
| 179 29 Aug 12:31 | **8.4** | no |
| 82 29 Aug 12:01 | **8.4** | no |

13.9 mm/h is heavy rain — it would be unmistakable even at 352×288 (visible streaks,
spray, mirror-like asphalt, pedestrians sheltering). It is not there.

The decisive test is same-camera, one hour apart, so lighting, angle and lens are held
constant:

- camera 1188, 27 Aug **11:00** (rain 0.0) → "medium grey, mostly matte, darker charcoal
  patches, no mirrorlike reflections"
- camera 1188, 27 Aug **12:00** (rain **13.9**) → "medium grey, mostly matte, slightly
  hazy, no reflections of vehicles, no glossy highlights"

Indistinguishable. The asphalt did not change state, so no measurable rain fell on that
street during the "13.9 mm/h" hour.

### Why: the camera sits 3.3 km (median) from its grid cell

Measured every camera against the centre of the Open-Meteo cell that supplies its rain
(`scripts/cell_distance_audit.py`, `data/followup_cell_distance.csv`):

| statistic | value |
|---|---|
| weather cells | 9 |
| camera→cell distance, median | **3.34 km** |
| camera→cell distance, p90 | 4.75 km |
| camera→cell distance, max | **5.47 km** |
| cameras >2 km from their cell | **79 / 100** |
| cameras >3 km from their cell | **60 / 100** |
| most cameras in one cell | 39 |
| wet-stratum eval frames >2 km from cell | **21 / 25** |

A tropical convective cell is 1–3 km across. A camera 3.3 km from the sample point is
routinely in a different rain shaft from the one being measured — in *both* directions:
it can be reported dry while raining there, and reported wet while dry. This is not a
small measurement error, it is a **mis-specification of the exposure variable**.

The old guardrail line ("rain field is coarse, ~9 cells, one cell holds 39 cameras")
was directionally right but understated the problem: the issue is not just that the
field is coarse, it is that the median camera is **3.3 km from the nearest sample point**.

### Consequences — and this strengthens the existing conclusion

1. **Every per-camera rain claim is unsupported.** The rain analysis already concluded
   "inconclusive" for other reasons (unstable β, leave-one-out sign flips). It is now
   clear the exposure variable is additionally attenuated by pure geographic mismatch,
   which biases β toward zero. The correct statement is stronger than "no detectable
   effect": **this design could not have detected a per-camera rain effect, and the null
   result must not be read as evidence of absence.**
2. **The wet-vs-dry detector comparison (F3) is not answerable with this data.** Not
   because the frames are low-res, but because we cannot identify frames for which it
   was measurably raining at the camera. The 25-frame `wet2` sheet below is still worth
   labeling — but with a new column asking the labeler to judge wetness from pixels, so
   the *observed* wet subset can be compared to the reported one. That turns the failure
   into a measurement study: "how well does a 3.3 km grid cell predict visible street
   wetness" — a genuinely publishable sub-result for a project about measuring urban
   congestion from cameras.
3. **Do not quote rain_mm as street-level rainfall anywhere** in the report, slides or
   dashboard. Frame it as "gridded regional rainfall at a sample point a median 3.3 km
   from the camera".

---

## F1 — Lowlight re-derived from actual sun times

`is_lowlight` was a clock rule (`hour < 7 | hour >= 18`). Replaced with civil twilight
from the real solar position for Bangkok (astral, observer 13.7563 N / 100.5018 E;
sunrise **06:06**, sunset **18:30** on 25 Aug → 18:30/06:06 on 31 Aug — my earlier
estimate of 06:08/18:24 was slightly off and is corrected here).

| rule | night frames | zero-detection (day) | zero-detection (night) | mean conf day → night | mean vehicles day → night |
|---|---|---|---|---|---|
| clock (`hour<7 │ hour>=18`) | 7,355 | 8.3% | 19.9% | 0.557 → 0.536 | 7.25 → 4.60 |
| **sun (civil twilight)** | **4,038** | 9.3% | **24.1%** | 0.556 → **0.522** | 7.02 → **3.73** |

**3,317 frames (12.4% of the corpus) were classified as "night" while the sun was up.**
Correcting this makes night degradation look *worse*, not better — which is the honest
direction: the clock rule was diluting the night group with lit frames. So the
"detector degrades at night" statement survives and is actually understated in the old
numbers.

Per-hour detail (`data/followup_lowlight_by_hour.csv`) shows where the two rules
disagree: hour 06 is 0% dark by sun (sunrise 06:06) but 100% "night" by clock, and hour
18 is only 2.6% dark. Hours 19–21 are dark under both.

Eval impact: **13 of the 25 "lowlight" eval frames were photographed with the sun up** —
matching the labeler's 7 explicit "not lowlight" notes (the other 6 were lit but the
labeler did not comment). The eval file now carries `is_lowlight_sun` so any re-cut is
one line.

Artefacts: `data/fact_lowlight_sun.parquet` (26,832 rows + `is_lowlight_clock`,
`is_lowlight_sun`), `data/followup_lowlight_correction.csv`,
`data/followup_lowlight_by_hour.csv`, `data/followup_lowlight_summary.json`,
`data/followup_rain_sun.csv`.

---

## F2 — Vehicle mix collapsed to 2 classes

The eval showed the detector cannot separate car/bus/truck (they are all 4+-wheel, and
vans/pickups/sam-lors wander between them) but can separate 2-wheel from 4+-wheel:
motorcycle precision was **1.00**. So the only defensible mix statistic is
**2-wheel vs 4+-wheel**.

| statistic | value |
|---|---|
| motorcycle precision (from labels) | 1.00 |
| motorcycle recall (from labels) | 0.3375 |
| citywide 2-wheel share, as detected | 9.97% |
| citywide 2-wheel share, recall-corrected | **24.7%** |
| per-camera 2-wheel share: min / median / max | 0.0% / 5.7% / 47.4% |

The recall-corrected figure (24.7%) is the one to quote if a citywide share is needed,
with the caveat that it assumes the eval's 0.34 recall transfers (n=100 frames, one
week). The per-camera spread (0% to 47%) is the more interesting and safer claim: **the
2-wheel share varies by camera far more than the 4+-wheel traffic does**, which is a
real finding about Bangkok (soi-scale vs arterial roads) that the class-confused
car/truck split was never going to show.

Artefacts: `data/followup_vehicle_mix.csv` (per camera),
`data/followup_vehicle_mix_summary.json`.

---

## F3 — Replacement wet sample at ≥1 mm/h

`data/eval_key_wet2.csv` + `data/eval_labeling_sheet_wet2.csv`: 25 frames, drawn at
**rain ≥ 1.0 mm/h**, daylight only (by sun), balanced:

- 25 distinct cameras (max 1 frame per camera)
- 4/4/4/4/3/3/3 frames across 25–31 Aug
- 6 weather cells represented
- rain range 1.0–3.9 mm/h

The pool was checked first: 5,047 frames at ≥1 mm/h exist across all 100 cameras
(rain up to 13.9 mm/h), so this sample is not scraping the barrel.

**New column `visibly_wet`** in the labeling sheet — the labeler judges from the pixels
whether the road is wet, instead of trusting the reported value. This is what turns F4
into a usable result: reported-wet vs observed-wet agreement can be scored directly.

Two sampling bugs found and fixed while building this, worth recording because they
would have silently re-created the original confound:
1. A naive round-robin across cameras put **21 of 25 frames in a single afternoon storm**
   on 25 Aug 14:00–15:00 — exactly the "one weather event" problem the sample exists to
   avoid. The ≥1 mm/h pool is storm-clustered.
2. Balancing on day alone then let **3 cameras supply 22 of 25 frames**, because
   overlapping cameras share hourly sampling slots.
The working sampler cycles days and, within each day, takes the least-used camera —
which is why the final sample has 25 distinct cameras and no date over 4 frames.

---

## Summary of what changes in the deliverable

| claim | before | now |
|---|---|---|
| wet-vs-dry detector effect | "not claimed" (sample too weak) | **not claimable — exposure variable invalid (F4)** |
| night degradation | 9.2% → 19.9% zero-detection | **9.3% → 24.1%** under true darkness |
| vehicle mix | cars/trucks (unusable) | **2-wheel vs 4+-wheel only**; 24.7% citywide, 0–47% per camera |
| rain as street-level | "coarse grid" | **median 3.3 km from camera — not street-level** |
| per-camera rain effect | "inconclusive" | **undetectable by design; null ≠ absence** |

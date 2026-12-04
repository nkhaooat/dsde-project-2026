# HANDOFF — GPU inference step (DONE 2026-11-15)

Project: ~/Project/dsde-project-2026 (DSDE Bangkok CCTV — PLAN.md rev. 4+)
Updated: 2026-11-15 ~22:52. **The GPU step is finished; both V100s are free again.**
The previous (pre-run) version of this file is archived as `HANDOFF.pre-inference.md`.

## Headline: the handed-over `infer.py` could not have produced a valid fact table

Four defects, all fixed and verified against ground truth before the GPU run.
Original preserved as `scripts/infer.py.orig-20261115T224002`.

1. **Crash on the first frame.** `for _, row, o in zip(chunk.iterrows(), outs)` —
   `iterrows()` yields a 2-tuple, so this raises `ValueError: not enough values to
   unpack`. Fixed to `for (_, row), o in zip(...)`.
2. **Leading-zero time corruption — 6,472 frames (24%).** `time` is an int in the CSV, so
   07:00:57 was stored as `70057`; `t[:2]` then read hour `"70"` and `timestamp` became
   `T70:00:57`. Every pre-10:00 frame had a malformed timestamp and silently failed the
   weather join. Fixed via `zfill(6)`; cross-checked against filename (26,832/26,832 agree).
3. **Weather joined to the wrong hour — off-by-one on every row.** `rain_for()` computed
   the correct `hh+1` label, then never used it, looking up `hh:00` instead. PLAN.md §3
   ("Frame 16:10 → interval 16:00–17:00, labeled 17:00") and the function's own docstring
   both require `hh+1`. Convention confirmed empirically against Open-Meteo `minutely_15`
   (hourly label 14:00 = sum of 13:15–13:45 slots). Also fixed the 23:00 wrap, which had
   produced hour `24:00` and a null join.
4. Length-mismatch `IndexError` when ultralytics returned fewer results than images — now
   routes into the per-image fallback instead.

**Missing dependency:** `.venv` had no pyarrow, so `to_parquet` failed outright (the
handoff's "venv ready" was wrong). Installed pyarrow 26.0.1 with
`uv pip install --python .venv/bin/python pyarrow` — this is a uv venv, there is no `pip` binary.

Added along the way: `--shard k/n`, `--limit`, `--run-id`, `--batch`; `scripts/enrich_fact.py`;
`scripts/build_eval_set.py`.

## Model decision: yolo11m @ imgsz 640

Smoke on 200 frames, both models:

| model | zero-det frames | motorcycle/frame | mean conf |
|---|---|---|---|
| yolo11n | 17.0% | 0.26 | 0.469 |
| yolo11m | 11.0% | 0.635 | 0.549 |

yolo11m finds 2.4x the motorcycles at higher confidence. **imgsz stays 640**: source frames
are only 352x288, so 640 already upsamples 1.8x past native, and a 960 test found *fewer*
motorcycles (72 vs 87 on 150 frames) at half the speed.

## Results — verified

`data/fact_yolo11m.parquet` — **26,832 rows, 26 columns**, 0 errors, 0 duplicate
image_path, 0 nulls in vpf_union / rain_mm / n_total / congestion_score /
weather_interval_end / rain_lag1h.

- 100 cameras, 7 days (20260825–31), hours 06–21. 9,116 focus_full + 17,716 non_focus_2perh.
- Detections: car 126,581 / truck 23,647 / motorcycle 17,468 / bus 7,435.
- `n_total > 0` on 88.5% of frames (3,084 empty).
- `vpf_union <= vpf_sum` on all rows, 0 violations; range 0.0–0.868.
- `rain_mm` non-null for **all** rows — the "21:00 may be null" caveat did not materialise.
- Runtime 109 s/shard at ~120–127 img/s/card, batch 32. Source shards kept:
  `data/fact_yolo11m_0-2.parquet`, `data/fact_yolo11m_1-2.parquet`.
- `data/sanity_plots.png` — 6 panels; `data/rain_by_camera.csv` — per-camera rain diagnostics.

## Findings that change the analysis plan

**1. Rain shows no aggregate effect.** The old handoff's "rain contrast pre-verified" claim
does not survive contact with the data. Focus cams, daylight 10–16: vpf_wet vs vpf_dry
differs only −4.8%..+8.6% across the 5 mixed cells; per-camera Spearman(vpf_union, rain_mm)
mean **rho = +0.011** (9 pos / 6 neg); dose-response flat (median vpf 0.053→0.057 from 0 to
2–4 mm).
Partly **confounded by design**: 27/28/29 Aug have *zero* dry daylight frames and 30 Aug is
Sunday. Within-day comparisons flip sign by date (+40% Tue, −26% Wed, −3% Sun, +122% Mon on
just 36 dry frames). Do not report a rain effect without a within-day, camera-fixed-effect
treatment — and expect weak/null. Flag the day confound in the deck.

**2. Diurnal peak is 17:00, with no distinct morning rush.** Verified real, not a timezone
bug: `timestamp` matches filename HHMMSS on all rows and per-camera peak hours spread across
7/11/14/16/17/18/19. Normalised per-camera profile: 0.48 @06, ~0.69–0.74 midday, 0.87 @17,
0.39 @20.

**3. Night degradation + one persistently bad camera.** Zero-det rate 9.2% day vs 19.9%
night; mean conf 0.556 vs 0.533; mean n_total 8.0 @17:00 → 3.4 @20:00. Do not read the
19:00–21:00 fall as pure demand — it is partly illumination/detector loss.
Camera **939** is 76–93% empty even at 08:00 and 14:00 (useless view, not low light); also
watch 206, 170, 127. Vision check confirmed 939 and 127 show clearly visible cars that scored
zero at night (genuine misses), while cam 170 midday was genuinely empty road.
Motorcycles visibly under-counted in dense right-edge clusters (vision A/B on the 17:35 jam
frame) — worth one guardrail line given the Bangkok congestion story.

## Next steps (all CPU)
1. ~~Hand-label `data/eval_set.csv`~~ **DONE 2026-12-04** — labels returned, scored in
   `REPORT_detector_eval.md` + `data/detector_eval_confusion.csv`. Headline: car P=1.00/R=0.87,
   truck P=0.24 (class confusion: vans/pickups/sam-lors labelled truck; 99/142 truck boxes sit
   in frames with no truck), motorcycle R=0.34. Crucially car/motorcycle have ZERO false
   positives and 0 empty-labelled frames got a detection, so occupancy/congestion is unaffected
   (vpf_union takes all boxes regardless of class). Two stratum-spec bugs exposed: "wet" was
   rain_mm>0 (57% of rows ≤0.5 mm/h; labeler called 19/25 wet frames dry) and is_lowlight is
   clock-based (<7 or >=18) so 7/25 "lowlight" frames were in daylight. Do NOT claim
   vehicle mix or a wet-vs-dry detector effect.
2. ROI sensitivity check (vpf includes background; §3 asks for it on focus cams).
3. BMA Aug2026 volumes, plausibility only:
   https://traffic.bangkok.go.th/re_intersection/intersection/2569/Aug2026.xlsx
4. Scrapers: Overpass (road class/BTS), data.bangkok.go.th districts, bmatraffic.com live-cam (Playwright).
5. Dashboard: Streamlit+Plotly, 3 pages — DONE, external data wired 2026-12-03, detector eval wired 2026-12-04.
6. Follow-ups DONE 2026-12-04 (`REPORT_eval_followups.md`):
   - Lowlight re-cut on real sun times: night zero-detection 8.3%→19.9% becomes 9.3%→24.1%
     (degradation was UNDERstated). 3,317 frames were "night" with the sun up.
   - Vehicle mix collapsed to 2-wheel vs 4+-wheel: 24.7% citywide recall-corrected, 0-47% per camera.
   - New wet sample at >=1mm/h ready: data/eval_labeling_sheet_wet2.csv (25 frames, 25 cameras,
     3-4/day, 6 cells) with a `visibly_wet` column for the labeler.
   - **BLOCKER FOUND: the rain variable is not street-level.** Median camera is 3.34 km from its
     Open-Meteo grid-cell centre (p90 4.75, max 5.47, 79/100 >2 km). Frames reporting 13.9 mm/h
     show matte dry asphalt; same-camera 1-h wet/dry pair is visually identical. So the wet-vs-dry
     comparison is NOT answerable with this data, and the per-camera rain null must be described
     as "undetectable by design", never "no effect". Resolution was NOT the cause.
7. TomTom key tested 2026-12-04 (`REPORT_tomtom_key.md`): it is a **Traffic API (real-time)** key —
   flowSegmentData/incidentDetails/routing all 200, every `traffic/trafficstats/*` historical call
   **403 Forbidden**. Traffic Stats is a separate MOVE-portal product with its own key, so Aug-2026
   speeds are still unavailable. What the key DID give: current-state flow at 100/100 cameras
   (median speed ratio 0.730, 28 cameras <0.6) and an independent road hierarchy, TomTom FRC vs our
   OSM road_class = **spearman 0.526 (n=96)** — a limitation statement, not validation. The Dec
   snapshot does not correlate with Aug congestion (−0.14), as expected across seasons.

## congestion_score — FROZEN (documented in PLAN.md §3)
Per camera, over all of that camera's sampled frames:
`(vpf_union − median_cam) / IQR_cam`, IQR = q75 − q25. Robust stats because per-frame vpf is
right-skewed with a hard floor at 0. Cameras with IQR == 0 get `congestion_defined=False` so
analysis excludes them instead of comparing a meaningless score (none currently trigger this).
No time window applied, deliberately, so the diurnal signal survives — score peaks +0.56 at
17:00, troughs −0.16 at 21:00, median-of-per-camera-medians exactly 0.0.

## Gotchas
- Run scripts from the project root (weights are in the root, not `scripts/`).
- Concatenate shards **before** `enrich_fact.py`; enrich expects the merged file. Enrich is
  idempotent and CPU-only, but recomputes congestion_score from whatever is in the file.
- `--shard k/n` splits by camera_id; re-running a shard overwrites that shard's parquet.
- Don't re-run `scripts/ingest_sample.py` unless intentionally changing sampling; it rewrites
  manifest.csv + qa_report.json and re-includes the 176 blank rows until re-filtered.
- Switching imgsz inside one process causes CUDA OOM from allocator fragmentation — use a
  fresh process, or `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.
- 26 blank-frame files may still be in the manifest — harmless, they score n_total=0.
- 27 Aug frame drop-out (74 vs ~90 frames/cam) stands as a flagged confounder.
- Source imagery is 352x288 (a few 348x261 / 246x205) — per-image dims are in the fact table.

# Implementation Report 2 — corrected specs run; rain verdict: inconclusive; Pattern Discovery is the working headline

Project: Bangkok CCTV Image Analysis (2026/1)
Date: 2026-11-15 ~23:45 (same evening as your review — all diagnostics run CPU-only, no new GPU time)
Reproducibility: every number below is produced by `scripts/rain_diagnostics.py` (committed), reading `data/fact_yolo11m.parquet` + the full image tree.

## 1. Fixed-effects correction accepted — Model A vs Model B, run tonight

You were right: our proposed camera×day×hour FE would have absorbed rain entirely (hourly rain is constant within camera-hour). We adopted your two-spec pair and clustered by weather_cell × date-hour.

| Spec | β (vpf per mm rain) | Clustered SE | t | n daylight frames |
|---|---|---|---|---|
| A: α_cam + δ_date + γ_hour | −0.00099 | 0.00054 | −1.84 | 26,478 |
| B: α_cam + λ_(date,hour) | −0.00059 | 0.00088 | −0.67 | 26,478 |

Spatial-unit view (your "9 cells not 1,000s of observations" point, taken literally): per-cell slopes with camera FE within cell — **5 positive / 2 negative, mean +0.0008, sd 0.0024** (7 of 9 cells estimable; 2 dropped for <2 cameras within the focus set / constant rain). The pooled negative β and the positive-majority per-cell slopes have **opposite signs**.

Per your trilemma this is row 3: *estimate changes substantially between specifications → relationship not robust to modeling assumptions.* Magnitudes are ~1% relative vpf per mm in every cut. Working conclusion, phrased as you suggested: "No consistent rain–occupancy association was detected under controlled comparison; the data are insufficient to determine the relationship."

Same-hour spatial contrast, focus cameras: of 103 daylight date-hours, 22 have simultaneously wet and dry **focus** cameras (median split 9 wet / 6 dry) — Model B is estimable but expected-wide; we will report it with its band, not as a headline.

## 2. Missingness during heavy rain (§5A) — ran it; reassuring result

Expected-observation grid: observed vs per-camera-hour median across dates, 100 cams × 7 days × hours, joined to cell rainfall at the frame's date-hour.

| rain bucket (mm) | 0 | 0–0.5 | 0.5–1 | 1–2 | 2–4 | 4+ |
|---|---|---|---|---|---|---|
| mean fraction missing | 0.008 | 0.022 | 0.002 | 0.020 | 0.008 | 0.006 |

No monotone relation — if anything the wettest buckets miss *less* than trace-rain hours. The 27 Aug drop-out is a **day-level** event: 7.6% missing that day vs 0.5% all other days, uniform across hours regardless of rain → server-side, not rain-censored. Consequences: (a) hourly rain models are not selection-biased in the way you worried; (b) date FE absorb the day effect; (c) we report it as a data-quality finding (sensor reliability EDA slide).

## 3. The 4+ mm dip (§3) — your suspicion confirmed, downgraded to appendix

Composition of the 469 daylight >4 mm frames: **9 distinct date-hours, 3 main dates** (27th 182, 29th 147, 31st 128), and **76% fall at 12:00–13:00 only**. That is ~4–5 events at fixed times of day — the dip is confounded with event timing and (per your cited wet-weather detection literature) with detection degradation, not cleanly behavioral. It gets one appendix line with this composition shown, no "stay-home" interpretation. If the eval set shows wet-condition detector recall loss, the dip becomes evidence of *measurement* effect instead — which arguably strengthens the measurement-quality story.

## 4. Schedule — accepted, and the first row is already done

| Date | Item | Status |
|---|---|---|
| Nov 16–17 | Rain models A/B, focus contrast, missingness | **Done 15 Nov** (this report) |
| Nov 18–19 | 100-frame annotation → P/R wet-vs-dry + detector rain sensitivity | Next; eval set ready (100 frames, 25×4 strata, truth columns open) |
| Nov 20 | Freeze primary analytical headline | Working headline now: **Pattern Discovery** (title: *Bangkok Traffic Intelligence: Discovering Urban Traffic Patterns from 61,319 CCTV Images*) |
| Nov 21–29 | Dashboard pages 1–3 (map + hour slider + frame gallery first; no full-archive cloud serving), clustering, charts | — |
| Nov 30–Dec 6 | QA, 15-min video, submission | — |

Your pivot criteria ("depends on one weather event / changes direction under basic controls / too uncertain") are met on two counts tonight, so Pattern Discovery is being built as the working headline while the Nov 20 freeze stays scheduled — the eval set can only strengthen or soften the rain chapter's role as the methods story, not resurrect it as the headline. Anomaly Explorer deferred per your priority table.

## 5. Agreements recorded

- Debugging workflow gets its own slide ("Data Quality Engineering: From Raw CCTV to Trusted Data") with your table as written.
- Night zero-rate 9.2%→19.9% stays a *warning flag* until the eval distinguishes low demand from missed detection; same discipline applied to the 2.4× motorcycle ratio — n vs m comparison was a model *choice*, not accuracy evidence. Ground-truth P/R is the only accuracy claim.
- Your overall frame accepted: insight-driven, not rainfall-driven; rain stays visible in dashboard + as the observational-confounding/measurement-error demonstration.

## 6. Admin

MyCourseVille group verified registered 15 Nov: **bignaynatty**, 5 members (≤6 limit respected). Deadline met.

## 7. Open for your review

1. Per-cell slope distribution (5+/2−, pooled sign opposite): is sign-consistency across the 9 cells the right robustness display, or would you prefer a cell-block bootstrap CI on the pooled β reported next to it? (We can add a 2-h time-block bootstrap as sensitivity either way.)
2. Model B on all 100 cameras (more contrast) vs focus-only (cleaner, full cadence): we plan to report both, B-all as primary since it inherits more of the 22 usable mixed hours — objection?
3. For the Nov 20 freeze: besides eval P/R, is there any additional check you'd require before accepting "inconclusive" as the rain chapter's final scientific verdict?

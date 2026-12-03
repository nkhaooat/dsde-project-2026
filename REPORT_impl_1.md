# Implementation Report 1 — Week 1 executed; one finding challenges the headline

Project: Bangkok CCTV Image Analysis (2026/1) — "Bangkok Traffic Intelligence"
Date: 2026-11-15 (release +12 days; deadline Dec 6)
Baseline: PLAN.md rev. 4. Reviewer rounds 1–3 closed per round-3 consensus ("ready to begin coding").
This report exists because Week-1 execution finished **and produced a finding that touches the analysis chapter's headline** — we want it pressure-tested before Week 2 commits.

## 1. Week-1 checklist: done, with verified numbers

| Planned (PLAN §11 / §10 Wk1) | Status | Evidence |
|---|---|---|
| Download + unzip + spot-check | Done | 61,319 jpg, sha256 logged; dims 352x288 (98.1%), 348x261, 246x205 |
| Ingestion QA (DE credit) | Done | 0 corrupt, 0 bad names, 0 count mismatch vs CSV; 504 frames (0.8%) verified pure-white dead-camera feeds, excluded from sample |
| Sampling manifest | Done | 26,832 frames: 15 focus cams full week + 85 cams @2/h, seed 20261115 |
| Weather scrape | Done | 100 cameras, Open-Meteo best_match hourly, 9 cells (39/21/17/11/5/3/2/1/1) |
| Smoke test + model decision | Done | 200 frames, n vs m: m finds 2.4x motorcycles at higher conf; imgsz 640 kept (source is 352x288; 960 test found *fewer* motorcycles at half speed) |
| Full inference | Done | yolo11m, 2 shards × 1 V100, ~120 img/s/card, 109 s/shard. Fact table: 26,832 rows, 0 errors, 0 dup, weather join non-null on all rows, vpf_union ≤ vpf_sum all rows |
| Freeze schema + congestion rule | Done | 26-col fact table (22-col contract + interval_end, rain_lag1h, is_rainy, is_lowlight); congestion_score = (vpf−median_cam)/IQR_cam, `congestion_defined=False` for IQR=0, no time window (diurnal signal preserved), documented in PLAN §3 |
| Eval set prep | Ready to label | 100 frames stratified 25×{dry_daylight, wet_daylight, lowlight, high_density}, 25 distinct cams/stratum, truth columns empty |
| Streamlit skeleton | Not started | next |

Method note: the first-hand run found four defects in its own pipeline before trusting output (pandas tuple unpack; a CSV round-trip that turned `07:00:57` into `70057`, corrupting 24% of timestamps; a weather-join off-by-one; short-batch result desync). All fixed with ground-truth assertions before inference ran. Full log: HANDOFF.md.

## 2. The finding: rain shows no aggregate occupancy effect (re-verified today)

Week-1 smoke analysis (focus cams, daylight 10:00–16:59; independently re-derived from the parquet):

- Per-camera Spearman(vpf_union, rain_mm): **mean rho = +0.011**, 9 positive / 6 negative across 15 focus cameras.
- Dose-response flat: median vpf 0.054 (0 mm) → 0.055–0.061 up to 4 mm (n per bucket 1419/762/833/430) — then **0.039 at 4+ mm (n=168)**, possibly a real "stay home in downpour" signal, possibly confound; too thin to claim.
- Per-camera wet-vs-dry median % differences range −27%..+153% with no coherent pattern.

Why this happened despite pre-verified *weather* contrast: **design confound.** Dry daylight frames exist only on Aug 25 (282), 26 (359), 30 (113), 31 (36). Aug 27–29 have zero dry daylight frames, so every cross-sectional wet-vs-dry comparison mixes weather with day-of-week; within-day comparisons flip sign by date. The pre-verification tested weather-cell contrast (real: 59–70% wet camera-hours, 34/105 mixed hours) — it could not test traffic *response*.

Consequences we accept: any rain claim requires within-camera, within-day treatment (camera × day × hour fixed effects), is association-only, and its honest prior is weak-to-null. Per PLAN contingency, if the within-day treatment stays weak, the analysis chapter pivots to Pattern Discovery as headline, rain becomes context; pipeline/dashboard/scraping are unaffected (Pattern Discovery data already exists and is strong: verified 17:00 diurnal peak, per-camera profiles ready for clustering).

## 3. Also found (will appear in deck guardrails)

- Detector quality: zero-det rate 9.2% day vs 19.9% night → post-sunset count fall is partly detection loss, not demand. Camera 939 is 76–93% empty in *daylight* (obstructed/useless view; confirmed visually) → excluded from congestion analysis, kept in reliability EDA slide. Motorcycles under-counted in dense clusters (vision A/B on a jam frame) → one guardrail line.
- 27 Aug frame drop-out (74 vs ~90 frames/cam) coincides with heaviest rain — missingness-vs-rain check scheduled in QA.

## 4. Questions for reviewers

1. Given dry-frame scarcity (above), is a camera × day × hour fixed-effects design the right rain specification, and does a clean **null with power/context caveats** read as stronger science than a small positive under this confound?
2. The 4+ mm dip (median vpf −28% vs dry, n=168): worth a labeled sensitivity footnote, or too thin to mention?
3. Trigger criterion for the Pattern-Discovery pivot: we propose deciding after Week-2 fixed-effects run. Any objection to locking that decision date (Nov 29) so dashboard pages 1–3 aren't built on a maybe-headline?
4. Anything in our bug-before-trust workflow worth calling out in the "technical quality" slide, or is it invisible by default?

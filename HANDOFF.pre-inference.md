# HANDOFF — GPU inference step (the only thing left that needs the V100s)

> ARCHIVED — this is the pre-run handoff, superseded 2026-11-15 ~22:52. It contains
> four bugs that would have corrupted the fact table; keep for history only.
> See HANDOFF.md for the current state.

Project: ~/Project/dsde-project-2026 (DSDE Bangkok CCTV — see PLAN.md there, rev. 4+)
Date: 2026-11-15 ~22:40. Everything CPU-side is DONE and verified. The two V100-32GB cards are being unloaded for another session; this file is the complete runbook for whoever picks up the GPU part.

## State on disk (all verified)
- `data/raw/cctv_images/` — 100 camera dirs, 61,319 jpg, 1.7 GB. Zip sha256 in `data/raw/download.log` (2a088ff18129120d2b2b81b270b3cb879328ba9ad9ccb69c8fb2b1febf88ce87).
- `data/qa_report.json` — ingestion QA: 0 corrupt, 0 bad names, 0 count mismatches vs CSV. 504 pure-white blank frames (dead feeds, 0.8%) — 176 of them were in the sample and have been REMOVED from the manifest. Dims 352x288 / 348x261 / 246x205 (per-image dims recorded in fact table). Focus cameras (full week): 1063,125,127,136,177,188,233,251,500,546,576,619,68,938,939. Seed 20261115.
- `data/manifest.csv` — 26,832 frames for inference (15 focus cams full week + 85 cams @2/h), columns: camera_id,date,time,relpath,sampling_strategy.
- `camera_weather.json` — hourly Bangkok-tz precip/temp/humidity/cloud/wind per camera, Open-Meteo best_match, 2026-08-25..31. 9 weather cells (39/21/17/11/5/3/2/1/1 cameras) — rain contrast pre-verified.
- `.venv/` — torch 2.14.1+cu126 (CUDA verified True, V100 PCIe seen), ultralytics, duckdb, pandas, pillow.
- `yolo11n.pt`, `yolo11m.pt` — weights cached at project root (no network needed).
- `scripts/infer.py` — ready (union-box VPF, weather join with preceding-hour rule, parquet out).

## To run (in order, from ~/Project/dsde-project-2026)
1. Smoke test (~5 min): `.venv/bin/python scripts/infer.py --smoke`
   Runs 200 random frames on yolo11n AND yolo11m, prints timing + count/vpf distributions.
   Judge: do motorcycle/bus counts look sane on Thai traffic? (Expect lots of cars, decent motorcycles; boats/river cams may read ~0.) Check `data/fact_yolo11{m,n}.parquet` sample rows + look at 2–3 overlay images (`results` from ultralytics, or just eyeball raw frames vs counts).
2. Decide model: prefer yolo11m unless smoke shows n is equally good AND time-pressed. Record decision.
3. Full run (~15–25 min on one card; batch 32, resumable = re-run same cmd; it overwrites the parquet, so for dual-GPU split the manifest by camera_id into two halves and run one per card with separate run ids, then concat):
   `.venv/bin/python scripts/infer.py --model yolo11m.pt`
4. Verify output: `data/fact_yolo11m.parquet` should have ~26,832 rows, n_total>0 for ~most frames, weather-cell join non-null for all, rain_mm non-null for all (frames map to hour intervals 06–20; 21:00-ish may be null).
5. Quick sanity plots (optional, in notebooks/): per-camera daily n_total heat, vpf vs rain scatter.

## Gotchas learned this session
- Open-Meteo hourly precip = sum over PRECEDING hour; infer.py already maps frame→containing interval.
- 26 blank-frame files may still slip into inference (tiny white JPEGs) — harmless, they'll get n_total=0; don't treat as detector failure.
- Ultralytics weights are in project root — run scripts from the project dir.
- VPF is union-of-boxes via a sweep-line in infer.py; sanity: vpf_union <= vpf_sum always.
- Don't re-run scripts/ingest_sample.py unless intentionally changing sampling (it rewrites manifest.csv + qa_report.json and will re-include the 176 blank rows until you re-filter).
- 27 Aug has real frame drop-out (74 vs ~90 frames/cam) on the heaviest-rain day — analysis confounder, keep flagged.

## After inference (CPU, any session)
- Freeze congestion_score normalization rule (decide: camera-median + IQR z on vpf_union over sampled frames; document in PLAN.md §3).
- Detectors' eval set: pick 100 frames stratified 25×{dry-daylight, wet-daylight, low-light, high-density} using rain_mm + timestamp + n_total from the fact table → hand-label (labelimg/CVAT) → P/R wet-vs-dry script.
- BMA Aug2026 volumes: https://traffic.bangkok.go.th/re_intersection/intersection/2569/Aug2026.xlsx (plausibility check only).
- Next scraping: Overpass (road class/BTS), data.bangkok.go.th districts, bmatraffic.com Playwright live-cam source.
- Dashboard skeleton: Streamlit+Plotly, 4 pages per PLAN.md §7.

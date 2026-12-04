# Pipeline diagrams

Drawn from the code at commit 5313872. Sources of the rendered images are the
`.mmd` files in `diagrams/`.

## 1. Overview: how the four components connect

Data Engineering sends sampled frames to YOLO inference and receives the
detections back into the fact table.

```mermaid
flowchart LR
  CCTV["<b>BMA CCTV</b><br/>100 cameras<br/>61,319 images<br/>25-31 Aug 2026"]
  WX["<b>Open-Meteo API</b><br/>hourly rain"]
  EXT["<b>External sources</b><br/>Longdo, TomTom,<br/>Traffy Fondue, OSM"]
  DE["<b>1. Data Engineering</b><br/>image QA and sampling<br/>26,832 frames<br/>fact table (Parquet)"]
  DS["<b>2. Data Science</b><br/>YOLO11m + occupancy<br/>K-Means, 3 profiles<br/>detector eval, rain tests"]
  BI["<b>3. BI Dashboard</b><br/>Streamlit + Plotly<br/>Traffic Explorer<br/>Pattern Discovery<br/>Data Quality and Rainfall"]
  INS["<b>4. Insights</b><br/>peak around 17:00<br/>weekend 0.78x weekday<br/>16 / 37 / 47 cameras"]
  CCTV --> DE
  WX --> DE
  DE <--> DS
  DE --> BI
  DS --> BI
  EXT --> BI
  BI --> INS
```

PNG for slides: [`diagrams/overview.png`](diagrams/overview.png)

## 2. Data lineage: scripts and files

```mermaid
flowchart TB
  RAW[/"data/raw/cctv_images (not committed)"/]
  INFO[/"cctv_info.csv"/]
  API["Open-Meteo archive API"] --> S0["fetch_camera_weather.py"] --> WJ[/"camera_weather.json"/]
  RAW --> S1["scripts/ingest_sample.py"]
  INFO --> S1
  S1 --> QAJ[/"qa_report.json"/]
  S1 --> MAN[/"manifest.csv: 26,832 frames"/]
  MAN --> S2["scripts/infer.py (YOLO11m, GPU)"]
  RAW --> S2
  WJ --> S2
  S2 --> SH[/"fact_yolo11m shards"/]
  SH -- "concatenate" --> FACT[("data/fact_yolo11m.parquet")]
  FACT <--> S3["scripts/enrich_fact.py<br/>rain lag, flags, congestion_score"]
  WJ --> S3
  FACT --> S4["scripts/cluster_cameras.py"]
  INFO --> S4
  S4 --> CL[/"camera_clusters.csv"/]
  FACT --> S5["scripts/rain_diagnostics_v2.py"]
  WJ --> S5
  S5 --> RD[/"dash_rain_models.csv<br/>dash_missingness*.csv"/]
  FACT --> S6["build_eval_set.py<br/>build_eval_package.py"]
  S6 --> HUM(["Human labels: 100 frames"])
  HUM --> S7["score_detector_eval.py"]
  S7 --> EV[/"detector_eval_*"/]
  FACT --> S8["followups_eval.py"]
  S8 --> FU[/"followup_*"/]
  PRE[/"Pre-exported files<br/>dash_longdo_*, dash_calendar_week,<br/>dash_external_stats, dash_frc_vs_osm,<br/>dash_traffy_daily, detector_eval_wetcheck"/]
  FACT --> APP["app/main.py (Streamlit)"]
  INFO --> APP
  CL --> APP
  RD --> APP
  EV --> APP
  FU --> APP
  PRE --> APP
```

PNG: [`diagrams/lineage.png`](diagrams/lineage.png)

## Notes

- Sampling: 15 focus cameras keep every frame (9,116 rows); the other 85 keep up
  to 2 frames per hour (17,716 rows).
- Image QA over 61,319 files: 0 corrupt, 504 flagged as tiny (under 2 KB).
- No script in `scripts/` concatenates the inference shards, or writes the files
  in the "pre-exported" box.
- Context scripts (`build_dim_camera.py`, `build_urban_context.py`,
  `fetch_poi.py`, `fetch_popnix.py`, `fetch_power_rain.py`,
  `match_flood_cameras.py`) write to `external/` and are left out of the diagrams.

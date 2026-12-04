# Bangkok Traffic Intelligence — DSDE 2026 group project

Turning 61,319 public Bangkok CCTV frames into a structured traffic dataset, then into
pattern findings and a working dashboard. Group project for 2110403 Data Science for
Data Engineers (CEDT, Chulalongkorn), deadline 6 Dec 2026.

## What is in here

| Path | What it is |
|---|---|
| `docs/PLAN.md` | the frozen analysis plan (rev. 4+, headline = Pattern Discovery) |
| `docs/HANDOFF.md` | engineering handoff: pipeline defects found and fixed, findings |
| `docs/REPORT_impl_1..4.md` | the four reports delivered to the external reviewer |
| `docs/Report_review*.md` | the reviewer's written responses to those reports |
| `docs/Extend_Plan*.md` | earlier scope-extension proposals (superseded by PLAN.md) |
| `docs/REPORT_detector_eval.md` | 100-frame blind detector evaluation |
| `docs/REPORT_eval_followups.md` | sun-time re-cut, 2-wheel mix, wet sample, **rain-geography finding** |
| `docs/REPORT_tomtom_key.md` | what TomTom's free key does and does not grant |
| `app/` | Streamlit + Plotly dashboard, 3 pages |
| `scripts/` | the whole pipeline: fetch → infer → enrich → analyse → score |
| `data/` | fact tables and derived artefacts (**not** the raw image archive) |
| `external/` | third-party data inventory and small derived inputs (`external/INVENTORY.md`) |

## The headline result

Per-camera occupancy profiles cluster into three stable daily shapes (morning-peaked,
all-day-busy, evening-peaked; silhouette 0.54, seed stability ARI 1.00 across 20 seeds).
The rainfall association is reported as **inconclusive**, deliberately: β is unstable
across specifications and flips sign when one weather cell or one date is dropped.

## Reproducing

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # or uv
# 1. raw archive -> manifest -> fact table (needs GPU)
.venv/bin/python scripts/infer.py --shard 0/2
# 2. enrich, cluster, diagnose
.venv/bin/python scripts/enrich_fact.py
.venv/bin/python scripts/cluster_cameras.py
.venv/bin/python scripts/rain_diagnostics_v2.py
# 3. dashboard
.venv/bin/streamlit run app/main.py --server.port 8533
```

Large reproducible inputs are deliberately not committed — regenerate them:
`external/osm/bangkok_highways.json` and `bangkok_poi.json` come from
`scripts/fetch_poi.py` with `external/osm/q_highways.ql` / `q_poi.ql`.

## Honest limitations (read before citing anything)

1. **Occupancy is not calibrated volume.** Counts are visible vehicles in one fixed
   camera view, and comparisons are within-camera against that camera's own baseline.
2. **Vehicle-type labels are unreliable at the class level.** Blind check: car precision
   1.00 / recall 0.87, but truck precision **0.24** — vans, pickups and sam-lors get
   labelled truck. Occupancy is computed from *all* boxes regardless of class, so this
   does not propagate to the congestion results. Vehicle mix is only reported as
   2-wheel vs 4+-wheel.
3. **Rain is not street-level.** Each camera's rainfall is sampled from an Open-Meteo
   grid cell whose centre is a **median 3.34 km** away (max 5.47 km). Frames reporting
   13.9 mm/h show visibly dry asphalt. The per-camera rain null is therefore
   *undetectable by design*, not evidence of absence.
4. **Seven days, one of each weekday.** Associations only, never causal claims.
5. **Detector degrades in true darkness:** zero-detection 9.3% day → 24.1% night (by
   civil twilight, not clock time).
6. **"Twin prototype", not a digital twin** — 10-minute static snapshots, one field of
   view per camera, zero incident labels.

## Data licensing

CCTV frames are BMA public traffic cameras. Derived third-party inputs keep their own
licences and are credited in `external/INVENTORY.md` (OSM ODbL, Open-Meteo CC-BY,
NASA POWER, Traffy Fondue public API, Longdo, BMA open data).

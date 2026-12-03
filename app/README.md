# Dashboard — Bangkok Traffic Intelligence (Streamlit)

Run:
```
cd ~/Project/dsde-project-2026
.venv/bin/streamlit run app/main.py --server.port 8533
```

Three pages, all reading `data/fact_yolo11m.parquet` (26,832 rows) + pre-exported CSVs.
No diagnostics are recomputed at runtime; `scripts/rain_diagnostics_v2.py` writes
`data/dash_rain_models.csv`, `dash_missingness.csv`, `dash_missingness_by_date.csv`.
External-context CSVs (`dash_longdo_*.csv`, `dash_calendar_week.csv`,
`dash_traffy_daily.csv`, `dash_external_stats.json`) are verified exports from
`~/clawd/dsde-gap-hunt/` (codex gap-hunt run 2026-12-03 — see RESULTS-SUMMARY.md there).

1. **Traffic Explorer** — 100-camera map (Plotly Scattermap/CARTO light basemap),
   coloured+size-scaled by occupancy/congestion/count, archetype filter, date + hour
   sliders, live metrics, and a camera panel with the real CCTV frame at the selected
   camera-hour plus an hourly bar chart vs the camera's own weekly median.
2. **Pattern Discovery** — the three shape-normalized archetypes with all camera
   profiles faint behind the cluster mean, mean-profile table, weekday/weekend ratio
   table (with the one-Saturday caveat), validation metrics, camera table.
3. **Data Quality & Rainfall** — the rainfall sensitivity chart (main specs with 95%
   clustered-SE bars + leave-one-out cells/dates, sign flips in red), missingness vs
   rain and by date (27 Aug highlighted), detector-validation placeholder, and the
   data-engineering control table.

## Tests (both must pass before any demo/recording)
```
.venv/bin/python tests/test_app_render.py        # all 3 pages render, widgets present
.venv/bin/python tests/test_app_interaction.py   # widgets propagate to data, images exist
.venv/bin/python tests/shoot_dashboard.py        # real Chromium screenshots -> data/dash_shots/
```

## Notes / gotchas
- Plotly 7 renamed the map trace: `go.Scattermapbox`→`go.Scattermap` and layout
  `mapbox_*`→`map_*`. Old names raise `Invalid property`.
- `cams` is indexed by camera_id: use `.reset_index(drop=True)` before selecting
  columns, and `drop=True` to avoid a duplicate `camera_id` column.
- Streamlit AppTest resolves `from_file` relative paths against the TEST file — pass
  `os.path.abspath(...)`.
- `use_container_width` is deprecated in Streamlit ≥1.5x; use `width="stretch"`.
- The browser tool refuses localhost URLs; use Playwright (hermes-runtime python3, NOT
  .venv — see below) for screenshots, or AppTest for headless logic checks.
- Full-page screenshots of Streamlit pages clip because sections render lazily on
  scroll; screenshot the specific element (e.g. the `<img>`) instead. Scroll the target
  heading into view first (`scroll_into_view_if_needed`) and take a viewport shot.
- `st.caption` has no stable `div.stCaption` CSS class (emotion-hashed) — locate captions
  by text: `pg.get_by_text("...").wait_for()`. Sidebar radio labels ALSO match page-area
  headings → `get_by_text` strict-mode violation; scope with
  `pg.get_by_test_id("stRadioGroup").get_by_text(...)`.
- Playwright is NOT in `.venv` — use the hermes-runtime `python3` for screenshot scripts.
- Streamlit for screenshots can't start via system `systemd-run` (auth prompt); use
  `systemd-run --user --unit=... streamlit run ... --server.headless true`
  (needs `export XDG_RUNTIME_DIR=/run/user/$(id -u)`), stop the unit afterwards.

# External data inventory — created 2026-11-23

All paths relative to project root. This is the acquisition state for the
"Urban Resilience" proposal gaps.

## Acquired (verified on disk)

| File | Source | Content | Coverage / caveats |
|---|---|---|---|
| external/bangkok-street-flooding-episodes-2021-2026.csv | github.com/aroblase/thailand-flood-data (CC BY 4.0, rebuilds BMA frd_dds + daily reports) | 1,762 standing-water episodes: date, district, road, location, depth_cm, verified duration, rain_mm | 2021-10-02 .. 2026-10-02. 2026: 327 episodes, Sep peak=161 (Sep 25 alone: 80). CCTV week (Aug 25-31, 2026): only 2 episodes citywide → Study D must be vulnerability-based, not flood-event-based |
| external/bma_flood_risk_2568.csv | data.bangkok.go.th flood_risk26 | 215 BMA flood-risk points, WGS84 lat/lng (cols mislabelled UTM_X/UTM_Y) | static "จุดเสี่ยงน้ำท่วม 68" layer — spatial vulnerability feature |
| external/bma_frd_dds.csv (+ _tis620 decoded) | data.bangkok.go.th frd_dds | official episode stat file, TIS-620 encoded | only 246 rows, 2023 only — superseded by GitHub episodes file |
| external/osm/bangkok_highways.json | Overpass (private.coffee mirror) | highway ways+nodes, camera bbox | OSM snapshot 2026-07-15, ODbL. Camera bbox 13.693–13.829 N, 100.390–100.635 E |
| external/osm/poi_*.json | Overpass via scripts/fetch_poi.py | schools/hospitals/transit/markets/shops/traffic-signals | resumable; check fetch_poi.log for completion |
| external/popnix/{rain,roads,canals}/*.json | flood.pop.in.th open API (attribution: "สำนักการระบายน้ำ กทม. ผ่าน POPNIX Flood" + สสน. for rain/river) | hourly snapshots: 308 rain stations (r1h/r3h/r24h), 248 road flood-depth sensors, ~203 canal level stations | ARCHIVE STARTS 2026-09-29 15:00 Thai. CCTV week (Aug) returns empty — do not cite POPNIX for August. Backfill via scripts/fetch_popnix.py (resumable, 0.3s sleep, limit 300 req/min/IP) |
| external/camera_flood_candidates.csv | scripts/match_flood_cameras.py | name-token match flood episodes ↔ camera Thai location strings | 39/100 cameras have flood history on their named road; CANDIDATES — manual review pending |
| external/dim_camera.csv | scripts/build_dim_camera.py | camera dim: OSM road_class/name/lanes/oneway/bridge, dist-to-road, flood-risk pts within 500m, episode history | median dist 2.7 m, all 100 <50 m; 44 primary/40 secondary; 25 cams near flood-risk points |

| external/bma_intersection_aug2026.xlsx | traffic.bangkok.go.th | BMA Aug 2026 (BE2569) intersection traffic volume survey: per-road counts split morning-peak / off-peak / evening-peak (cars, pickups, large/small buses, trucks) | 166 rows, sheet สค69, TIS-flavored Thai headers. Independent volume plausibility check for YOLO peak/off-peak ratios — the closest public substitute for missing speed data |
| external/power_camera_rain.csv | NASA POWER API (MERRA-2, PRECTOTCORR, no key) | daily rainfall 2026-08-24..31 at each of the 100 camera points | gridded rain source #2 for measurement-resolution chapter |
| external/compare_rain_sources_camera_day.csv | derived | Open-Meteo 9-cell daily sum vs POWER/MERRA-2 per camera-day, n=700 | pearson 0.593 / spearman 0.649; asymmetric: 100 camera-days OM-wet/POWER-dry, 0 reverse; per-day corr -0.62..+0.56 |
| external/bem_mrt_ridership.csv | investor.bemplc.co.th | MRT Blue+Orange avg daily ridership by month, 2555-2569 BE (Aug 2569 = 444.3k trips/day; weekday 521.4k) | citywide rail activity context, monthly only |
| external/traffy_flood_<win>.jsonl | publicapi.traffy.in.th/share/teamchadchart/search | geo-tagged citizen flood complaints: ticket_id, coords, timestamp, last_activity, state, description, photos | CCTV week: 91-160/day; Sep 24-26 peak: 3,337 / 7,309 / 7,160/day. CAVEATS: problem_type param IGNORED (filter client-side, done); API 500s on wide windows → one-day windows; category field empty. SEMANTICS RESOLVED 2026-12-03 (gap-hunt G4, 18,651 obs → 11,004 unique tickets, 7,647 repeats ALL identical): timestamp = report time per official definition (usable creation proxy); windows return CURRENT record state, not history; status history needs a change log. Audit: ~/clawd/dsde-gap-hunt/data/traffy_ticket_audit.csv |
| longdo congestion index (gap-hunt 2026-12-03) | traffic.longdo.com city congestion index (free public, 5-min) | 2,016/2,016 readings covering Aug 25-31 full week; YOLO hourly congestion r=0.653 (n=112), 0.711 on hours ≥90 cams, residual r=0.237 after date+hour demeaning | Citywide probe-vehicle index — congestion SUBSTITUTE signal, not per-camera speeds. Copies in data/dash_longdo_*.csv (wired into dashboard page 2). Full report ~/clawd/dsde-gap-hunt/results/G1-speeds.md |

## Still missing

- Independent historical traffic speeds for Aug 2026 (TomTom paid; BMA travel-time surveys 2017–2025; iTIC public archives end 2023/2025). BMA Aug2026 intersection volumes (above) are the public substitute — volumes, not speeds. GAP-HUNT 2026-12-03: external congestion VALIDATION now closed free via the Longdo index (above); actual km/h remains key-gated — demo script ready (~/clawd/dsde-gap-hunt/scripts/tomtom_traffic_stats_demo.py; TomTom MOVE trial key needed, card requirement UNVERIFIED). TomTom's free public Traffic Index download covers only Jan–Jun 2025 — useless for Aug 2026.
- Eval ground-truth labels: data/eval_labeling_sheet.csv n_*_true still empty (100 frames ready; package distributed, awaiting returned sheets — human-only task).
- View direction / numeric bearing per camera: true bearing still manual. GAP-HUNT: OSM road-axis proxies computed for 100/100 cams (~/clawd/dsde-gap-hunt/data/bearing_all_cameras.csv); optical-flow method impossible (min frame gap 429 s).
- School-term/event calendar: CLOSED 2026-12-03 (gap-hunt G2) — data/calendar_week.csv in gap-hunt dir, wired into dashboard page 1. School exceptions/protests remain UNVERIFIED, not coded absent.
- Flood-candidate acceptance: camera_flood_candidates.csv 39 matches + 28 new exact-OSM-road discoveries = 67 candidates; review sheet (98 REVIEW / 2 REJECT, all 100 cams) at ~/clawd/dsde-gap-hunt/data/flood_review_sheet.csv — awaiting one manual accept pass.

## Dead ends (verified 2026-11-23, don't retry)

- daily.tmd.go.th — unreachable from this host (DNS/connect fail), so no TMD rain-gauge ground truth.
- traffic.longdo.com/camera.json — iTIC network cams (Pattaya etc.), not the BMA 100; no view bearing.
- POPNIX "api.flood.co.uk" (from the proposal draft) — domain does not exist; real API is flood.pop.in.th.
- Open-Meteo is already the fact table's source; TMD alternative blocked; CHIRPS CHC endpoint unreachable — MERRA-2 via NASA POWER is the second source that works.
- (The old "traffyfondue API investigation pending" gap is RESOLVED — see traffy_flood_*.jsonl above.)

## Scripts

- scripts/fetch_popnix.py — POPNIX hourly backfill (rain|roads|canals [start] [stop])
- scripts/fetch_poi.py — chunked Overpass POI fetch (resumable)
- scripts/fetch_power_rain.py — NASA POWER daily rain at the 100 camera points (resumable)
- scripts/fetch_traffy.py — Traffy Fondue flood complaints, one-day windows (resumable)
- scripts/match_flood_cameras.py — flood episode ↔ camera name matcher
- scripts/build_dim_camera.py — spatial dim_camera builder
- scripts/build_urban_context.py — per-camera POI features -> dim_urban_context.csv

## Rate/etiquette notes

- overpass-api.de main instance refuses this host (406); use private.coffee, kumi fallback. Monolithic POI union query times out — chunked layers work.
- POPNIX: free, no key, CC-style attribution required, not an official warning source; null = no reading, never coerce to 0.

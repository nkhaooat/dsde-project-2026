# TomTom key test — 2026-12-04

**Verdict: the key is a Traffic API (real-time) key, not a Traffic Stats (historical) key.
It cannot supply Aug 2026 speeds. The rain-geography blocker from `REPORT_eval_followups.md`
§F4 therefore stands, and no money has bought us a fix.**

What was actually tested, with real HTTP codes:

| endpoint | product | result |
|---|---|---|
| `traffic/services/4/flowSegmentData/absolute/10/json` | Traffic API v4, real-time | **200** — full data |
| `traffic/services/5/incidentDetails` | Traffic API v5, incidents | **200** — 277 KB of incidents |
| `search/2/reverseGeocode`, `routing/1/calculateRoute` | Search / Routing | **200** |
| `traffic/trafficstats/areaanalysis/1` (POST) | Traffic **Stats**, historical | **403 "You are not allowed to access this endpoint"** |
| `traffic/trafficstats/searchjobs/1` | Traffic Stats job API | **403** |
| `traffic/services/4/flowSegmentData/historic/...` | archived flow | **401** |
| `trafficstats/1/*` (bare) | — | **404** |

Traffic Stats also runs on a *different* account system: it requires a MOVE account at
move.tomtom.com with a 30-day trial, and its key is issued from the MOVE menu. A
developer-portal Traffic API key is a separate product and is not accepted. So the
distinction is not "free tier is missing historical" — the two products are separately
provisioned, and this key is on the real-time one.

## What the key does give us: a current-state snapshot at all 100 cameras

`data/tomtom_camera_flow.csv` — 100/100 cameras returned data, 0 errors
(`scripts/tomtom_probe.py`, snapshot 2026-12-04 05:21 UTC = 12:21 Bangkok):

| statistic | value |
|---|---|
| cameras with flow data | 100 |
| median current speed | 24 km/h |
| median speed/free-flow ratio | **0.730** |
| 10th percentile ratio | 0.497 |
| cameras below 0.6 ratio | **28** |
| cameras at exactly free flow | 30 |
| road closures reported | 1 (camera 556) |
| FRC mix | FRC0 ×1, FRC2 ×39, FRC3 ×23, FRC4 ×37 |

The free-flow values behave like real per-segment limits, not defaults — the same FRC
class shows different free-flow speeds (28 km/h vs 83 km/h for two FRC2 points), so the
ratio is meaningful within the snapshot.

## Why this does NOT rescue the wet-vs-dry question

The snapshot is **4 December 2026, 12:21 Bangkok**, three months and one season after the
CCTV week. Correlating it against the August congestion scores:

- corr(Aug congestion score, Dec speed ratio) = **−0.137**
- corr(Aug congestion score, Dec current speed) = **+0.041**

n=100 cameras, so that is a null. It has to be: December is cool/dry season, August is
monsoon — the road network is not in the same state, and a single midday snapshot has no
time dimension. Using this to validate August would be exactly the kind of
cross-period substitution that the reviewer would (correctly) reject.

## The one genuinely new thing it produced

TomTom's FRC (functional road class) is an independent, commercial road hierarchy. Compared
against our OSM `road_class` from `external/dim_camera.csv`:

| | FRC0 | FRC2 | FRC3 | FRC4 |
|---|---|---|---|---|
| primary | 1 | 27 | 11 | 5 |
| secondary | 0 | 8 | 9 | 23 |
| tertiary | 0 | 1 | 1 | 6 |
| trunk | 0 | 2 | 0 | 0 |

Spearman correlation of the two hierarchies: **0.526 (n=96)**.

That is a moderate, honest agreement — useful as a *limitation* statement rather than a
validation win: our OSM-derived road class is a reasonable but imperfect proxy for the
commercial hierarchy, which matters because the archetype story leans on
"commuter corridor vs arterial" language that implicitly assumes a road hierarchy.

## What would actually get us Aug 2026 speeds

1. **MOVE Traffic Stats trial** (30 days, self-service at move.tomtom.com, and the docs say
   "start yourself") — a *different key* from the one tested. Area Analysis accepts a date
   range up to 366 days and would return per-segment average/median/percentile speeds for
   Aug 25–31 in one asynchronous job. This is the only realistic route to real Aug 2026 speeds.
   Needs a MOVE signup; card requirement unconfirmed.
2. **Archive the real-time API going forward** — the key we have works today. If the
   project ever extends past Aug 2026, a polling script at the 10-min frame cadence would
   build a genuine speed series for exactly the 100 camera points. Costs nothing but
   storage and 2,500 requests/day is enough for ~100 cameras × 15 polls/day.
3. Leave speeds out. The Longdo citywide index (r=0.653 hourly vs our occupancy, already
   wired into the dashboard) is the defensible external signal, and it is honest about
   being a citywide congestion index rather than per-camera speeds.

## Key handling

The key is in `scripts/tomtom_probe.py` as a default and was passed on the command line
during testing. It is a free-tier developer key, but it should be moved to an env var
(`TOMTOM_KEY`) before this repo goes anywhere public, and the key should be rotated if it
was ever pasted into a group chat.

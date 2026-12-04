"""TomTom Traffic API probe with the free developer key.

Findings recorded by this script's run (2026-12-04):
  * Traffic API v4 (real-time) -> HTTP 200. flowSegmentData, incidentDetails, routing, search.
  * Traffic Stats API (historical) -> HTTP 403 "You are not allowed to access this endpoint"
    for every /traffic/trafficstats/* path, and 401/403 elsewhere. The free developer key
    is scoped to the Traffic API product only. Historical speeds for Aug 2026 are NOT
    reachable with it.

What this script therefore produces:
  data/tomtom_camera_flow.csv        current speed + free-flow ratio at each of the 100 cameras
  data/tomtom_camera_flow_summary.json
These are a 2026-12-04 snapshot, NOT Aug 2026. Their only use is a sanity anchor: the
free-flow ratio distribution a real FCD product reports at these exact points, which can be
compared with the CCTV occupancy ordering as an order-of-magnitude plausibility check.

Run: .venv/bin/python scripts/tomtom_probe.py
"""
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
KEY = os.environ.get("TOMTOM_KEY")
if not KEY:
    raise SystemExit("Set TOMTOM_KEY (free developer-portal Traffic API key). "
                     "Note: a Traffic API key does NOT grant Traffic Stats (historical).")
BASE = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"

info = pd.read_csv(os.path.join(ROOT, "cctv_info.csv"), dtype={"camera_id": str})
info = info.dropna(subset=["latitude", "longitude"])

rows = []
for r in info.itertuples():
    q = urllib.parse.urlencode({"point": f"{r.latitude},{r.longitude}", "key": KEY,
                                "unit": "KMPH"})
    try:
        with urllib.request.urlopen(f"{BASE}?{q}", timeout=20) as resp:
            d = json.load(resp).get("flowSegmentData", {})
    except Exception as e:
        rows.append(dict(camera_id=r.camera_id, error=str(e)[:120]))
        continue
    ff = d.get("freeFlowSpeed")
    cur = d.get("currentSpeed")
    rows.append(dict(
        camera_id=r.camera_id,
        road_name=d.get("roadName") or d.get("streetName"),
        frc=d.get("frc"),
        current_speed_kmph=cur,
        free_flow_kmph=ff,
        current_travel_time_s=d.get("currentTravelTime"),
        free_flow_travel_time_s=d.get("freeFlowTravelTime"),
        confidence=d.get("confidence"),
        road_closure=d.get("roadClosure"),
        speed_ratio=round(cur / ff, 4) if cur and ff else None,
    ))
    time.sleep(0.25)

out = pd.DataFrame(rows)
out.to_csv(os.path.join(DATA, "tomtom_camera_flow.csv"), index=False)

ok = out[out.error.isna()] if "error" in out else out
summary = {
    "snapshot_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "api_product": "Traffic API v4 (real-time) — NOT Traffic Stats (historical)",
    "cameras_total": int(len(out)),
    "cameras_with_flow": int(len(ok)),
    "errors": int(out.error.notna().sum()) if "error" in out else 0,
    "speed_ratio_median": round(float(ok.speed_ratio.median()), 4) if len(ok) else None,
    "speed_ratio_p10": round(float(ok.speed_ratio.quantile(0.1)), 4) if len(ok) else None,
    "cameras_below_0_6_ratio": int((ok.speed_ratio < 0.6).sum()) if len(ok) else 0,
    "frc_distribution": ok.frc.value_counts().to_dict() if len(ok) else {},
}
json.dump(summary, open(os.path.join(DATA, "tomtom_camera_flow_summary.json"), "w"), indent=1)
print(json.dumps(summary, indent=1))
print()
print(ok.nlargest(5, "speed_ratio")[["camera_id", "current_speed_kmph", "free_flow_kmph",
                                     "speed_ratio"]].to_string(index=False))
print("...")
print(ok.nsmallest(5, "speed_ratio")[["camera_id", "current_speed_kmph", "free_flow_kmph",
                                      "speed_ratio"]].to_string(index=False))

"""How far is each camera from its weather grid-cell centre, and does that explain
why 'wet' frames look dry?

The 2026-12-04 eval found 19/25 'wet' frames look dry. Two candidate explanations:
  (a) resolution — 352x288 cannot show rain
  (b) the gridded weather value does not describe that street
This script tests (b) quantitatively: camera-to-cell-centre distance.

Outputs
  data/followup_cell_distance.csv      per camera: coords, cell, distance_km, rain stats
  data/followup_cell_distance_summary.json
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def haversine_km(lat1, lon1, lat2, lon2):
    from math import asin, cos, radians, sin, sqrt
    r = 6371.0
    p1, p2 = radians(lat1), radians(lat2)
    dp, dl = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dp / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    return 2 * r * asin(sqrt(a))


facts = pd.read_parquet(os.path.join(DATA, "fact_lowlight_sun.parquet"))
facts["camera_id"] = facts.camera_id.astype(str)
info = pd.read_csv(os.path.join(ROOT, "cctv_info.csv"), dtype={"camera_id": str})

# weather_cell_id in the fact table is stored as "lat_lon" of the cell centre
cells = facts.weather_cell_id.dropna().unique()
print("distinct weather cells:", len(cells), "sample:", list(cells)[:3])

rows = []
for cid, g in facts.groupby("camera_id"):
    ci = info[info.camera_id == cid]
    if ci.empty:
        continue
    lat, lon = float(ci.latitude.iloc[0]), float(ci.longitude.iloc[0])
    cell = g.weather_cell_id.dropna().iloc[0]
    clat, clon = [float(x) for x in str(cell).split("_")]
    rows.append(dict(
        camera_id=cid, lat=lat, lon=lon, cell=str(cell),
        cell_lat=clat, cell_lon=clon,
        dist_km=round(haversine_km(lat, lon, clat, clon), 3),
        frames=len(g),
        rain_gt1_frames=int((g.rain_mm >= 1.0).sum()),
        rain_max=round(float(g.rain_mm.max()), 2),
        mean_rain_gt0=round(float(g[g.rain_mm > 0].rain_mm.mean()) if (g.rain_mm > 0).any() else 0, 3),
    ))
d = pd.DataFrame(rows).sort_values("dist_km", ascending=False)
d.to_csv(os.path.join(DATA, "followup_cell_distance.csv"), index=False)

# per-cell camera counts (the "one cell holds 39 cameras" caveat, re-measured)
cell_counts = d.cell.value_counts()
summary = {
    "cells": int(d.cell.nunique()),
    "cameras": int(len(d)),
    "dist_km_median": round(float(d.dist_km.median()), 3),
    "dist_km_max": round(float(d.dist_km.max()), 3),
    "dist_km_p90": round(float(d.dist_km.quantile(0.9)), 3),
    "cameras_over_2km_from_cell": int((d.dist_km > 2).sum()),
    "cameras_over_3km_from_cell": int((d.dist_km > 3).sum()),
    "max_cameras_in_one_cell": int(cell_counts.max()),
    "cell_with_most_cameras": str(cell_counts.idxmax()),
    "rain_ge1_exposure": {
        "cameras_with_any": int((d.rain_gt1_frames > 0).sum()),
        "frames_total": int(d.rain_gt1_frames.sum()),
    },
}
json.dump(summary, open(os.path.join(DATA, "followup_cell_distance_summary.json"), "w"),
          indent=1)

pd.set_option("display.width", 200)
print(json.dumps(summary, indent=1))
print("\n=== cameras furthest from their cell centre ===")
print(d.head(12)[["camera_id", "dist_km", "rain_gt1_frames", "rain_max"]].to_string(index=False))
print("\n=== camera 1188 (the same-camera dry/wet test) ===")
print(d[d.camera_id == "1188"][["camera_id", "dist_km", "cell", "rain_gt1_frames",
                                "rain_max"]].to_string(index=False))
print("\n=== evaluation 'wet' sample distances ===")
key = pd.read_csv(os.path.join(DATA, "eval_key.csv"), dtype={"camera_id": str})
w = key[key.stratum == "wet_daylight"].merge(d[["camera_id", "dist_km"]], on="camera_id",
                                             how="left")
print("n=%d  dist_km median %.2f  max %.2f  >2km: %d" %
      (len(w), w.dist_km.median(), w.dist_km.max(), int((w.dist_km > 2).sum())))

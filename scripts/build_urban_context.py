#!/usr/bin/env python3
"""Build dim_urban_context: per-camera POI features from external/osm/poi_*.json.

Requires scripts/fetch_poi.py to have completed (check external/osm/fetch_poi.log).
Output: external/dim_urban_context.csv (join to dim_camera.csv on camera_id).
"""
import json
from pathlib import Path

import pandas as pd
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent.parent
OSM = ROOT / "external" / "osm"

# feature -> (poi file, radius_m)
SPEC = {
    "schools_1km": ("poi_school", 1000),
    "hospitals_1km": ("poi_hospital", 1000),
    "transit_stops_1km": ("poi_transit", 1000),
    "markets_1km": ("poi_market", 1000),
    "shops_500m": ("poi_shop", 500),
    "signals_500m": ("poi_traffic", 500),
}


def load_layer(name: str):
    fp = OSM / f"{name}.json"
    if not fp.exists() or fp.stat().st_size < 5000:
        return None
    pts = []
    for e in json.loads(fp.read_text())["elements"]:
        if e["type"] == "node":
            pts.append(Point(e["lon"], e["lat"]))
        elif e.get("center"):
            pts.append(Point(e["center"]["lon"], e["center"]["lat"]))
    return pts


def main() -> None:
    dim = pd.read_csv(ROOT / "external/dim_camera.csv")
    # dim_camera.csv has no lon/lat cols; re-read from cctv_info via camera_id
    info = pd.read_csv(ROOT / "cctv_info.csv")[["camera_id", "latitude", "longitude"]]
    dim = dim.merge(info, on="camera_id", how="left")
    cam_pts = [Point(x, y) for x, y in zip(dim.longitude, dim.latitude)]
    # degree->meter approx at Bangkok latitude
    DEG_M_LAT = 111_000
    DEG_M_LON = 111_000 * 0.971  # cos(13.75)

    feats = {}
    for feat, (layer, radius) in SPEC.items():
        pts = load_layer(layer)
        if pts is None:
            print(f"{feat}: layer {layer} missing, skipped")
            continue
        r_deg_lat = radius / DEG_M_LAT
        r_deg_lon = radius / DEG_M_LON
        counts = []
        for cp in cam_pts:
            counts.append(
                sum(
                    1
                    for p in pts
                    if abs(p.x - cp.x) < r_deg_lon and abs(p.y - cp.y) < r_deg_lat
                )
            )
        feats[feat] = counts
        print(f"{feat}: from {len(pts)} POIs")

    # distance to nearest transit station (MRT/BTS)
    transit = load_layer("poi_transit")
    if transit:
        dmin = []
        for cp in cam_pts:
            ds = [
                ((p.x - cp.x) * DEG_M_LON) ** 2 + ((p.y - cp.y) * DEG_M_LAT) ** 2
                for p in transit
            ]
            dmin.append(round(min(ds) ** 0.5, 1) if ds else None)
        feats["dist_transit_m"] = dmin

    out = pd.concat([dim[["camera_id"]], pd.DataFrame(feats)], axis=1)
    out.to_csv(ROOT / "external/dim_urban_context.csv", index=False)
    print(f"rows={len(out)} -> external/dim_urban_context.csv")
    print(out.describe().loc[["mean", "50%", "max"]].to_string())


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build dim_camera: spatial join of the 100 project cameras onto
OSM road segments + BMA flood-risk points + flood-episode name matches.

Inputs:
  cctv_info.csv                                  (camera lat/lng)
  external/osm/bangkok_highways.json             (Overpass ways+nodes, ODbL)
  external/bma_flood_risk_2568.csv               (WGS84 flood risk points)
  external/camera_flood_candidates.csv           (road-name episode matches)
Output:
  external/dim_camera.csv
"""
import json
from pathlib import Path

import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parent.parent


def load_osm(fp: Path) -> gpd.GeoDataFrame:
    data = json.loads(fp.read_text())
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in data["elements"] if e["type"] == "node"}
    recs = []
    for e in data["elements"]:
        if e["type"] != "way":
            continue
        pts = [nodes[n] for n in e.get("nodes", []) if n in nodes]
        if len(pts) < 2:
            continue
        t = e["tags"]
        recs.append(
            {
                "osm_id": e["id"],
                "geometry": LineString(pts),
                "highway": t.get("highway"),
                "name_th": t.get("name:th") or t.get("name"),
                "lanes": t.get("lanes"),
                "oneway": t.get("oneway"),
                "bridge": t.get("bridge"),
                "tunnel": t.get("tunnel"),
                "junction": t.get("junction"),
            }
        )
    gdf = gpd.GeoDataFrame(recs, crs="EPSG:4326").to_crs("EPSG:3857")
    return gdf


def main() -> None:
    info = pd.read_csv(ROOT / "cctv_info.csv")
    cams = gpd.GeoDataFrame(
        info[["camera_id", "location", "location_en", "latitude", "longitude"]],
        geometry=[Point(x, y) for x, y in zip(info.longitude, info.latitude)],
        crs="EPSG:4326",
    ).to_crs("EPSG:3857")

    roads = load_osm(ROOT / "external/osm/bangkok_highways.json")

    # nearest segment per camera
    out_rows = []
    for _, cam in cams.iterrows():
        geom = cam["geometry"]
        d = roads.distance(geom)
        i = d.idxmin()
        r = roads.loc[i]
        out_rows.append(
            {
                "camera_id": cam["camera_id"],
                "osm_way_id": r["osm_id"],
                "road_class": r["highway"],
                "road_name_th": r["name_th"],
                "dist_to_road_m": round(d.min(), 1),
                "lanes": r["lanes"],
                "oneway": r["oneway"],
                "is_bridge": r["bridge"] is not None,
                "is_tunnel": r["tunnel"] is not None,
            }
        )
    dim = pd.DataFrame(out_rows)

    # flood risk points: within-500m count + distance to nearest
    fr = pd.read_csv(ROOT / "external/bma_flood_risk_2568.csv")
    fr = fr.dropna(subset=["UTM_X", "UTM_Y"])
    frg = gpd.GeoDataFrame(
        fr, geometry=[Point(x, y) for x, y in zip(fr.UTM_X, fr.UTM_Y)], crs="EPSG:4326"
    ).to_crs("EPSG:3857")
    risk_ids, risk_dists = [], []
    for geom in cams.geometry:
        dd = frg.distance(geom)
        risk_dists.append(round(dd.min(), 1))
        risk_ids.append(int((dd <= 500).sum()))
    dim["flood_risk_pts_500m"] = risk_ids
    dim["dist_nearest_risk_pt_m"] = risk_dists

    # episode-history feature from name-matched candidates
    cand_fp = ROOT / "external/camera_flood_candidates.csv"
    if cand_fp.exists():
        cand = pd.read_csv(cand_fp)
        agg = (
            cand.groupby("camera_id")
            .agg(flood_episodes_5y=("episode_date", "count"), flood_max_depth_cm=("depth_cm", "max"))
            .reset_index()
        )
        dim = dim.merge(agg, on="camera_id", how="left")
    dim[["flood_episodes_5y", "flood_max_depth_cm"]] = dim[
        ["flood_episodes_5y", "flood_max_depth_cm"]
    ].fillna(0)

    dim.to_csv(ROOT / "external/dim_camera.csv", index=False)
    print(f"rows={len(dim)}")
    print("road_class distribution:\n", dim.road_class.value_counts().to_string())
    print("dist_to_road_m: median", dim.dist_to_road_m.median(), ">50m:", int((dim.dist_to_road_m > 50).sum()))
    print("cams with flood-risk pt within 500m:", int((dim.flood_risk_pts_500m > 0).sum()))
    print("cams with flood episode history:", int((dim.flood_episodes_5y > 0).sum()))


if __name__ == "__main__":
    main()

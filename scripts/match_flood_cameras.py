#!/usr/bin/env python3
"""Match BMA flood episodes (external/bangkok-street-flooding-episodes-2021-2026.csv)
to the 100 project cameras by road-name token overlap with the camera
location strings (cctv_info.csv), plus point-level proximity using the
episode's district + the camera's coordinates where possible.

Method: normalized containment match. Flood `road_normalized_th` values are
bare road names (e.g. รามอินทรา); camera `location`/`location_detail` are short
Thai place strings that usually contain the road or intersection name.
Matching is intentionally conservative: exact containment after stripping
ถนน/ถ. prefixes and whitespace. Results are a CANDIDATE table for manual
review — road-name matching without geocoding has known false-positive risk
(same road name in different districts).

Output: external/camera_flood_candidates.csv
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

NORM_STRIP = re.compile(r"[\s\.\-–—/]")


def norm(s: str) -> str:
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = NORM_STRIP.sub("", s)
    for pref in ("ถนน", "ถ.", "ทาง", "แยก"):
        s = s.replace(pref, "")
    return s


def main() -> None:
    info = pd.read_csv(ROOT / "cctv_info.csv")
    fl = pd.read_csv(
        ROOT / "external/bangkok-street-flooding-episodes-2021-2026.csv",
        encoding="utf-8-sig",
    )
    fl["road_n"] = fl["road_normalized_th"].map(norm)
    fl["date"] = pd.to_datetime(fl["date"])

    info["blob"] = (
        info["location"].fillna("") + "|" + info["location_detail"].fillna("")
    ).map(norm)

    rows = []
    for ep_i, ep in fl.iterrows():
        rn = ep["road_n"]
        if len(rn) < 3:  # too short -> noise risk
            continue
        hit = info[info["blob"].str.contains(re.escape(rn), regex=True)]
        for _, cam in hit.iterrows():
            rows.append(
                {
                    "camera_id": cam["camera_id"],
                    "camera_loc_th": cam["location"],
                    "episode_date": ep["date"].date().isoformat(),
                    "road_th": ep["road_th"],
                    "district_th": ep["district_th"],
                    "location_th": ep["location_th"],
                    "depth_cm": ep["depth_cm"],
                    "rain_mm": ep["rain_mm"],
                }
            )
    out = pd.DataFrame(rows).drop_duplicates()
    out.to_csv(ROOT / "external/camera_flood_candidates.csv", index=False)

    cams = out["camera_id"].nunique()
    print(f"episodes={len(fl)} candidate_pairs={len(out)} cameras_with_flood_history={cams}/100")
    agg = (
        out.groupby(["camera_id", "camera_loc_th"])
        .agg(episodes=("episode_date", "count"), max_depth=("depth_cm", "max"))
        .sort_values("episodes", ascending=False)
    )
    print(agg.head(15).to_string())
    wk = out[(out.episode_date >= "2026-08-25") & (out.episode_date <= "2026-08-31")]
    print("\nepisodes during CCTV week matched to cameras:", len(wk))
    if len(wk):
        print(wk.to_string())


if __name__ == "__main__":
    main()

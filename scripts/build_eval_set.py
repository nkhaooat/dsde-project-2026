#!/usr/bin/env python3
"""Build the 100-frame hand-label eval set (docs/PLAN.md §3).

Stratified 25 x {dry-daylight, wet-daylight, low-light, high-density} from the
fact table. Writes a deterministic CSV plus a contact-sheet-ready manifest.

Strata:
  dry_daylight  : rain_mm == 0 and not lowlight
  wet_daylight  : rain_mm >  0 and not lowlight
  lowlight      : is_lowlight (before 07:00 or from 18:00)
  high_density  : top-quartile n_total within daylight frames (any rain)

Balanced across cameras: within each stratum, round-robin over cameras sorted by
size so no single camera dominates a stratum. Seed fixed for reproducibility.
"""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FACT = ROOT / "data" / "fact_yolo11m.parquet"
OUT = ROOT / "data" / "eval_set.csv"
SEED = 20261115


def balanced_sample(pool, n, rng):
    """Round-robin across cameras so each contributes at most ~equal share."""
    by_cam = {c: g.sample(frac=1, random_state=rng).index.tolist()
              for c, g in pool.groupby("camera_id")}
    order = sorted(by_cam, key=lambda c: -len(by_cam[c]))
    picked = []
    while len(picked) < n and any(by_cam[c] for c in order):
        for c in order:
            if by_cam[c] and len(picked) < n:
                picked.append(by_cam[c].pop())
    return pool.loc[picked]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=25, help="per stratum")
    a = ap.parse_args()
    d = pd.read_parquet(FACT)
    d["hour"] = pd.to_datetime(d["timestamp"]).dt.hour
    day = d[(d.hour >= 7) & (d.hour < 18)]
    q75 = day["n_total"].quantile(.75)

    strata = {
        "dry_daylight": day[(day.rain_mm == 0)],
        "wet_daylight": day[(day.rain_mm > 0)],
        "lowlight": d[d.is_lowlight == 1],
        "high_density": day[day.n_total >= q75],
    }
    rng = SEED
    parts = []
    for name, pool in strata.items():
        k = min(a.n, len(pool))
        if k < a.n:
            print(f"WARNING: {name} only has {len(pool)} frames (<{a.n})")
        s = balanced_sample(pool, k, rng).copy()
        s["eval_stratum"] = name
        parts.append(s)
    ev = pd.concat(parts).reset_index(drop=True)
    # drop accidental cross-stratum duplicates, keep first (stratum priority order above)
    ev = ev.drop_duplicates(subset=["image_path"]).reset_index(drop=True)

    cols = ["eval_stratum", "camera_id", "timestamp", "image_path", "image_width", "image_height",
            "n_car", "n_bus", "n_truck", "n_motorcycle", "n_total", "vpf_union",
            "mean_detection_confidence", "rain_mm", "rain_lag1h", "hour",
            "n_car_true", "n_bus_true", "n_truck_true", "n_motorcycle_true", "n_total_true"]
    for c in cols:
        if c not in ev.columns:
            ev[c] = pd.NA
    ev = ev[cols]
    ev.to_csv(OUT, index=False)
    print(f"wrote {OUT} rows={len(ev)}")
    print(ev.groupby("eval_stratum").agg(
        n=("image_path", "size"), cams=("camera_id", "nunique"),
        mean_detected=("n_total", "mean"), mean_rain=("rain_mm", "mean")).round(2).to_string())
    print("\nhigh_density threshold n_total >= %.0f" % q75)


if __name__ == "__main__":
    main()

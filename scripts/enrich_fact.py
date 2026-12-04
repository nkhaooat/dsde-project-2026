#!/usr/bin/env python3
"""Enrich the YOLO fact table to docs/PLAN.md §3 schema.

Adds fields the detector run does not produce but the frozen contract requires:
  - weather_interval_end   (start + 1h, Asia/Bangkok)
  - rain_lag1h             (preceding-hour rain; wet roads persist after rain stops)
  - is_rainy / is_lowlight convenience flags for stratified eval sampling

Deterministic, CPU-only, idempotent. Re-running on an already-enriched file is safe.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FACT = ROOT / "data" / "fact_yolo11m.parquet"


def main():
    d = pd.read_parquet(FACT)
    w = json.load(open(ROOT / "camera_weather.json"))
    idx = {cam: ({t: i for i, t in enumerate(v["hourly"]["time"])}, v["hourly"]["precipitation"])
           for cam, v in w.items()}

    def lag1(row):
        """Precipitation over the hour PRECEDING the frame's own interval."""
        cam = row["camera_id"]
        if cam not in idx:
            return None
        m, rain = idx[cam]
        # row.weather_interval_start is the interval start (local, no tz)
        start = pd.Timestamp(row["weather_interval_start"])
        prev_end = start.strftime("%Y-%m-%dT%H:00")  # label of interval ending at `start`
        i = m.get(prev_end)
        return rain[i] if i is not None else None

    if "weather_interval_end" not in d.columns:
        d["weather_interval_end"] = (
            pd.to_datetime(d["weather_interval_start"]) + pd.Timedelta(hours=1)
        ).dt.strftime("%Y-%m-%dT%H:%M")
    if "rain_lag1h" not in d.columns:
        d["rain_lag1h"] = d.apply(lag1, axis=1)

    hour = pd.to_datetime(d["timestamp"]).dt.hour
    d["is_rainy"] = (d["rain_mm"] > 0).astype("Int64")
    # low-light = before 07:00 or from 18:00 (see hourly zero-rate/confidence curve)
    d["is_lowlight"] = ((hour < 7) | (hour >= 18)).astype("Int64")

    # congestion_score (docs/PLAN.md §3): per-camera robust z on vpf_union.
    #   baseline = camera median + IQR over ALL of that camera's sampled frames.
    #   Cameras with IQR == 0 (a constant/dead view, e.g. 939) cannot be normalised;
    #   they get score 0.0 and congestion_defined=False so analysis can exclude them
    #   instead of silently producing inf/NaN.
    g = d.groupby("camera_id")["vpf_union"]
    med, q25, q75 = g.transform("median"), g.transform(lambda s: s.quantile(.25)), \
        g.transform(lambda s: s.quantile(.75))
    iqr = (q75 - q25)
    defined = iqr > 0
    d["congestion_score"] = ((d["vpf_union"] - med) / iqr.where(defined)).fillna(0.0).astype(float)
    d.loc[~defined, "congestion_score"] = 0.0
    d["congestion_defined"] = defined.fillna(False).astype(bool)

    d.to_parquet(FACT, index=False)
    print(f"wrote {FACT} rows={len(d)} cols={len(d.columns)}")
    print("null rain_lag1h:", int(d["rain_lag1h"].isna().sum()),
          "| null interval_end:", int(d["weather_interval_end"].isna().sum()))
    print("cols:", ", ".join(d.columns))


if __name__ == "__main__":
    main()

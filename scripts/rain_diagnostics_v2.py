#!/usr/bin/env python3
"""Rain diagnostics v2 (2026-11-16) — fixes all three defects found in review of
Implementation Report 2 (v1 kept as rain_diagnostics.py for provenance):
  1. proper one-way cluster sandwich (S_g = X_g'e_g; meat = sum S_g S_g'),
     correct finite-sample adjustment G/(G-1)*(n-1)/(n-k), sqrt only the target element
  2. missingness on ALL 100 cameras with a complete expected camera x date x hour grid
     (zero-frame hours included); no causal attribution for the 27 Aug event
  3. per-cell slopes: intercept + camera dummies (+ optional hour FE), all cells
     incl. single-camera (temporal variation), separate all-cam / focus variants
Adds per reviewer: hourly camera-level aggregation (B-all primary / B-focus / B-frame),
leave-one-cell-out and leave-one-date-out sensitivity on B-all.
CPU-only, numpy. Run from project root.
"""
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def daylight(d):
    return d[(d.hour >= 6) & (d.hour <= 20)]


df = pd.read_parquet(os.path.join(ROOT, "data/fact_yolo11m.parquet"))
df["ts"] = pd.to_datetime(df["timestamp"])
df["date"] = df.ts.dt.strftime("%Y-%m-%d")
df["hour"] = df.ts.dt.hour
df["dh"] = df.date + " " + df.hour.astype(str).str.zfill(2)
df["camera_id"] = df.camera_id.astype(str)
FOCUS = sorted(df[df.sampling_strategy == "focus_full"].camera_id.unique())


def fit(y, X, groups, target=-1):
    """OLS + one-way cluster-robust SE with conventional adjustment."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ beta
    XtXi = np.linalg.pinv(X.T @ X)
    meat = np.zeros((X.shape[1], X.shape[1]))
    gs = pd.Series(groups)
    G = 0
    for _, idx in gs.groupby(gs.values).indices.items():
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
        G += 1
    n, k = X.shape
    adj = G / (G - 1) * (n - 1) / (n - k) if G > 1 else 1.0
    vcov = XtXi @ meat @ XtXi
    se = np.sqrt(max(adj * vcov[target, target], 0.0))
    return beta[target], se, n, G


def dummies(s, drop_first=True):
    return pd.get_dummies(s, drop_first=drop_first).values.astype(float)


def model_frame(sub, kind):
    Xs = [np.ones((len(sub), 1)), dummies(sub.camera_id)]
    if kind == "A":
        Xs += [dummies(sub.date), dummies(sub.hour)]
    else:
        Xs += [dummies(sub.dh)]
    X = np.c_[tuple(Xs) + (sub.rain_mm.values,)]
    return fit(sub.vpf_union.values.astype(float), X,
               (sub.weather_cell_id + "|" + sub.dh).values)


def model_hourly(sub, outcome="mean_vpf"):
    X = np.c_[np.ones((len(sub), 1)), dummies(sub.camera_id), dummies(sub.dh),
              sub.rain_mm.values]
    return fit(sub[outcome].values.astype(float), X,
               (sub.weather_cell_id + "|" + sub.dh).values)


print("=== 1. frame-level models (correct cluster SE, conventional adj)")
day = daylight(df)
for kind, label in [("A", "A: cam+date+hour FE"), ("B", "B: cam+date-hour FE")]:
    b, se, n, G = model_frame(day, kind)
    print(f"{label}: beta={b:+.5f} se={se:.5f} t={b/se:+.2f} | n={n} clusters={G}")

print("\n=== 2. hourly camera-level aggregation (06:00-20:59, consistent with frame models)")
hr = daylight(df).groupby(["camera_id", "date", "hour"], as_index=False).agg(
    mean_vpf=("vpf_union", "mean"), median_vpf=("vpf_union", "median"),
    n_frames=("vpf_union", "size"), rain_mm=("rain_mm", "first"),
    weather_cell_id=("weather_cell_id", "first"),
    sampling_strategy=("sampling_strategy", "first"))
assert hr.hour.between(6, 20).all(), "non-daylight hour in hourly table"
assert len(hr) <= hr.camera_id.nunique() * hr.date.nunique() * 15, "hourly grid overflow"
print("camera-hours:", len(hr), "| cameras:", hr.camera_id.nunique())
hr["dh"] = hr.date + " " + hr.hour.astype(str).str.zfill(2)
b, se, n, G = model_hourly(hr)
print(f"B-all HOURLY  (primary):  beta={b:+.5f} se={se:.5f} t={b/se:+.2f} n={n} clusters={G}")
hbf = hr[hr.camera_id.isin(FOCUS)]
b, se, n, G = model_hourly(hbf)
print(f"B-focus HOURLY (sensit.): beta={b:+.5f} se={se:.5f} t={b/se:+.2f} n={n} clusters={G}")
b, se, n, G = model_frame(day, "B")
print(f"B-frame (sampling sensit): beta={b:+.5f} se={se:.5f} t={b/se:+.2f} n={n} clusters={G}")

print("\n=== 3. leave-one-out robustness (B-all hourly)")
print("leave-one-cell-out:")
for cell in sorted(hr.weather_cell_id.unique()):
    b, se, n, G = model_hourly(hr[hr.weather_cell_id != cell])
    print(f"  drop {cell}: beta={b:+.5f} se={se:.5f} t={b/se:+.2f} n={n}")
print("leave-one-date-out:")
for d in sorted(hr.date.unique()):
    b, se, n, G = model_hourly(hr[hr.date != d])
    print(f"  drop {d}: beta={b:+.5f} se={se:.5f} t={b/se:+.2f} n={n}")

print("\n=== 4. per-cell temporal slopes (corrected: intercept+camFE[+hourFE])")
for label, pool in [("all-cam", df), ("focus  ", df[df.camera_id.isin(FOCUS)])]:
    for hfe in [False, True]:
        slopes = {}
        for cell, sub in daylight(pool).groupby("weather_cell_id"):
            if sub.rain_mm.std() < 1e-9:
                continue
            Xc = [np.ones((len(sub), 1)), dummies(sub.camera_id)]
            if hfe:
                Xc.append(dummies(sub.hour))
            Xc = np.c_[tuple(Xc) + (sub.rain_mm.values,)]
            b, se, n, G = fit(sub.vpf_union.values.astype(float), Xc,
                              sub.dh.values, target=-1)
            slopes[cell] = (b, se)
        bv = np.array([v[0] for v in slopes.values()])
        print(f"  {label}{' +hourFE' if hfe else '       '}: "
              f"{int((bv>0).sum())}+/{int((bv<0).sum())}- of {len(bv)} | "
              + " ".join(f"{c.split('_')[0][-3:]}:{v[0]:+.4f}({v[1]:.4f})" for c, v in slopes.items()))

print("\n=== 5. missingness — ALL cameras, complete grid (hours 06-21)")
obs = defaultdict(int)
base = os.path.join(ROOT, "data/raw/cctv_images")
for cam in os.listdir(base):
    for fn in os.listdir(os.path.join(base, cam)):
        d, t = fn[-19:-11], fn[-10:-6]
        if 6 <= int(t[:2]) <= 21:
            obs[(cam, f"{d[:4]}-{d[4:6]}-{d[6:]}", int(t[:2]))] += 1
dates = sorted(df.date.unique())
cell_of = (df[["camera_id", "weather_cell_id"]].drop_duplicates()
           .set_index("camera_id").weather_cell_id.to_dict())
w = json.load(open(os.path.join(ROOT, "camera_weather.json")))
rain_lookup = {cam: dict(zip(v["hourly"]["time"], v["hourly"]["precipitation"]))
               for cam, v in w.items()}

rows = []
for cam in cell_of:
    cam_hours = {h: [obs.get((cam, d, h), 0) for d in dates] for h in range(6, 22)}
    for h in range(6, 22):
        exp = np.median(cam_hours[h])
        if exp <= 0:
            continue  # camera does not run this hour on a typical day
        rl = rain_lookup.get(cam, {})
        for d, o in zip(dates, cam_hours[h]):
            rain = rl.get(f"{d}T{min(h+1,23):02d}:00")
            if rain is None:
                continue
            rows.append((cam, d, h, o, exp, max(exp - o, 0) / exp, rain))
oc = pd.DataFrame(rows, columns=["camera_id", "date", "hour", "obs", "exp",
                                 "frac_missing", "rain"])
print("camera-hour cells:", len(oc), "| cameras:", oc.camera_id.nunique(),
      "| cams with zero-frame hours:", int(oc[oc.obs == 0].camera_id.nunique()))
bk = oc.assign(bucket=pd.cut(oc.rain, [-0.001, 0.001, 0.5, 1, 2, 4, 100],
                             labels=["0", "0-0.5", "0.5-1", "1-2", "2-4", "4+"]))
print(bk.groupby("bucket", observed=True).agg(
    n=("frac_missing", "size"), mean_frac_missing=("frac_missing", "mean"),
    pct_hours_zero_frames=("obs", lambda s: (s == 0).mean())).round(4).to_string())
print("by date:", oc.groupby("date").frac_missing.mean().round(4).to_dict())
# within-date check (reviewer: bucket table may be temporal confounding, not rain)
dmean = oc.groupby("date").frac_missing.transform("mean")
oc["fm_rel"] = oc.frac_missing - dmean
bk2 = oc.assign(bucket=pd.cut(oc.rain, [-0.001, 0.001, 0.5, 1, 2, 4, 100],
                              labels=["0", "0-0.5", "0.5-1", "1-2", "2-4", "4+"]))
print("within-date excess missing by bucket (frac_missing minus date mean):")
print(bk2.groupby("bucket", observed=True).agg(n=("fm_rel", "size"),
      mean_excess=("fm_rel", "mean"), median_excess=("fm_rel", "median")).round(4).to_string())
print("rain by date (mean mm/h):", oc.groupby("date").rain.mean().round(2).to_dict())

print("\n=== 6. heavy-rain composition (corrected wording)")
h4 = daylight(df)
h4 = h4[h4.rain_mm > 4]
c = h4.hour.value_counts()
print("frames>4mm:", len(h4), "| hour12 share:", round(c.get(12, 0) / len(h4) * 100, 1),
      "% | hour12+13:", round((c.get(12, 0) + c.get(13, 0)) / len(h4) * 100, 1),
      "% | distinct date-hours:", h4.dh.nunique(), "| dates:", h4.date.nunique())

# --- dashboard exports (consumed by app/, no recompute at runtime) ---
D = os.path.join(ROOT, "data")
tab = bk.groupby("bucket", observed=True).agg(
    n=("frac_missing", "size"), mean_frac_missing=("frac_missing", "mean"),
    pct_hours_zero_frames=("obs", lambda s: (s == 0).mean())).reset_index()
tab.to_csv(os.path.join(D, "dash_missingness.csv"), index=False)
oc.groupby("date", as_index=False).agg(mean_frac_missing=("frac_missing", "mean"),
                                       rain=("rain", "mean")).to_csv(
    os.path.join(D, "dash_missingness_by_date.csv"), index=False)

rows = []
for label, sub in [("A: cam+date+hour FE (frame)", day), ("B: cam+date-hour FE (frame)", day)]:
    b, se, n, G = model_frame(sub, label[0])
    rows.append(dict(spec=label, beta=b, se=se, t=b / se, n=n, clusters=G))
b, se, n, G = model_hourly(hr); rows.append(dict(spec="B-all hourly (primary)", beta=b, se=se, t=b / se, n=n, clusters=G))
b, se, n, G = model_hourly(hbf); rows.append(dict(spec="B-focus hourly", beta=b, se=se, t=b / se, n=n, clusters=G))
for cell in sorted(hr.weather_cell_id.unique()):
    b, se, n, G = model_hourly(hr[hr.weather_cell_id != cell])
    rows.append(dict(spec=f"drop cell {cell}", beta=b, se=se, t=b / se, n=n, clusters=G))
for d in sorted(hr.date.unique()):
    b, se, n, G = model_hourly(hr[hr.date != d])
    rows.append(dict(spec=f"drop date {d}", beta=b, se=se, t=b / se, n=n, clusters=G))
pd.DataFrame(rows).to_csv(os.path.join(D, "dash_rain_models.csv"), index=False)
print("dashboard exports written: dash_missingness.csv, dash_missingness_by_date.csv, dash_rain_models.csv")

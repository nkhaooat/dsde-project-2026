#!/usr/bin/env python3
"""Rain diagnostics per reviewer: usable contrast, missingness, 4+mm composition,
Model A (camera+date+hour FE) and Model B (camera + date-hour FE) with honest
cell-level uncertainty. CPU-only, numpy."""
import numpy as np, pandas as pd, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
df = pd.read_parquet(os.path.join(ROOT, "data/fact_yolo11m.parquet"))
df["ts"] = pd.to_datetime(df["timestamp"])
df["date"] = df.ts.dt.strftime("%Y-%m-%d")
df["hour"] = df.ts.dt.hour
df["dh"] = df.date + " " + df.hour.astype(str).str.zfill(2)
focus = df[df.sampling_strategy == "focus_full"].copy()
print("=== 0. focus camera cell composition")
print(focus.groupby("weather_cell_id").camera_id.nunique().to_string())

print("\n=== 1. usable wet/dry contrast among FOCUS cameras, daylight 06-20")
g = focus[(focus.hour >= 6) & (focus.hour <= 20)].groupby(["dh", "weather_cell_id"]).agg(
    wet=("rain_mm", lambda s: s.iloc[0] >= 0.1)).reset_index()
f2 = focus[(focus.hour >= 6) & (focus.hour <= 20)].merge(
    g, on=["dh", "weather_cell_id"])
rows = []
for dh, sub in f2.groupby("dh"):
    st = set(zip(sub.weather_cell_id, sub.wet))
    cells_any = sub.weather_cell_id.nunique()
    wet_st = set(sub[sub.wet].camera_id)
    dry_st = set(sub[~sub.wet].camera_id)
    rows.append(dict(dh=dh, n_cells=cells_any, mixed=len(wet_st) > 0 and len(dry_st) > 0,
                     n_focus_wet=len(wet_st), n_focus_dry=len(dry_st)))
ct = pd.DataFrame(rows)
print("daylight date-hours:", len(ct), "| focus cams in >=2 cells:", int((ct.n_cells > 1).sum()),
      "| usable mixed (focus cams both states):", int(ct.mixed.sum()))
print("median split among usable:", ct[ct.mixed][["n_focus_wet", "n_focus_dry"]].median().to_dict())

print("\n=== 2. missingness vs rain (full corpus, hourly)")
# observed frames per camera-date-hour from filenames
obs = defaultdict(int)
base = os.path.join(ROOT, "data/raw/cctv_images")
for cam in os.listdir(base):
    for fn in os.listdir(os.path.join(base, cam)):
        d, t = fn[-19:-11], fn[-10:-6]
        obs[(cam, f"{d[:4]}-{d[4:6]}-{d[6:]}", int(t[:2]))] += 1
oc = pd.DataFrame([(c, d, h, n) for (c, d, h), n in obs.items()],
                  columns=["camera_id", "date", "hour", "obs"])
# expected per camera-hour = median across other dates
med = oc.groupby(["camera_id", "hour"]).obs.transform("median")
oc["exp"] = np.where(med > 0, med, np.nan)
oc = oc.dropna(subset=["exp"])
oc["missing"] = (oc["exp"] - oc["obs"]).clip(lower=0)
oc["frac_missing"] = oc.missing / oc["exp"]
# attach cell rain for that date-hour from fact (cell hourly rain is unique)
ch = df[["weather_cell_id", "dh"]].drop_duplicates()
cell_of = focus[["camera_id", "weather_cell_id"]].drop_duplicates()
oc = cell_of.merge(oc, on="camera_id")
oc["dh"] = oc.date + " " + oc.hour.astype(str).str.zfill(2)
rain_map = df.groupby(["weather_cell_id", "dh"]).rain_mm.first()
oc["rain"] = [rain_map.get((c, h), np.nan) for c, h in zip(oc.weather_cell_id, oc.dh)]
oc = oc.dropna(subset=["rain"])
b = oc.assign(bucket=pd.cut(oc.rain, [-0.001, 0.001, 0.5, 1, 2, 4, 100],
                            labels=["0", "0-0.5", "0.5-1", "1-2", "2-4", "4+"]))
tab = b.groupby("bucket", observed=True).agg(
    n=("frac_missing", "size"), mean_frac_missing=("frac_missing", "mean"),
    pct_frames_any_missing=("missing", lambda s: (s > 0).mean()))
print(tab.round(4).to_string())
sep = oc[oc.date == "2026-08-27"]
print("27 Aug only: mean frac_missing", round(sep.frac_missing.mean(), 3),
      "| other days", round(oc[oc.date != '2026-08-27'].frac_missing.mean(), 3))

print("\n=== 3. 4+ mm heavy-rain frames composition (fact table, daylight)")
h4 = df[df.rain_mm > 4]
print("n frames:", len(h4), "| distinct date-hours:", h4.dh.nunique(),
      "| cells:", h4.weather_cell_id.nunique(), "| cams:", h4.camera_id.nunique())
print("by date:", h4.date.value_counts().sort_index().to_dict())
print("by cell:", h4.weather_cell_id.value_counts().to_dict())
print("by hour:", h4.hour.value_counts().sort_index().to_dict())

print("\n=== 4. Models A & B (vpf_union ~ rain_mm)")
def ols(y, X):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    return beta, resid

day = df[(df.hour >= 6) & (df.hour <= 20)].copy()
y = day.vpf_union.values.astype(float)
cam_d = pd.get_dummies(day.camera_id, drop_first=True).values.astype(float)
date_d = pd.get_dummies(day.date, drop_first=True).values.astype(float)
hr_d = pd.get_dummies(day.hour, drop_first=True).values.astype(float)
dh_d = pd.get_dummies(day.dh, drop_first=True).values.astype(float)
rain = day.rain_mm.values.astype(float)
ones = np.ones((len(day), 1))

for name, X in [("A: cam+date+hour FE", np.c_[ones, cam_d, date_d, hr_d, rain]),
                ("B: cam+date-hour FE", np.c_[ones, cam_d, dh_d, rain])]:
    beta, resid = ols(y, X)
    b_rain = beta[-1]
    # cluster SE by weather_cell_id x date-hour
    day["_cl"] = day.weather_cell_id + "|" + day.dh
    Xc = X
    XtXi = np.linalg.pinv(Xc.T @ Xc)
    meat = np.zeros_like(XtXi)
    for _, idx in day.groupby("_cl").indices.items():
        r = resid[idx, None] * Xc[idx]
        meat += r.T @ r
    se_clustered = np.sqrt(XtXi @ meat @ XtXi)[-1, -1]
    ncell = day.weather_cell_id.nunique()
    adj = min(1.0, ncell / (ncell - 1) * len(day) / (len(day) - X.shape[1]))
    print(f"{name}: beta_rain = {b_rain:+.5f} per mm | cluster SE(cellxhour) = {se_clustered*np.sqrt(adj):.5f} "
          f"| t = {b_rain/(se_clustered*np.sqrt(adj)):+.2f} | n = {len(day)}")

# per-cell slopes (sign consistency across the 9 spatial units)
slopes = {}
for cell, sub in day.groupby("weather_cell_id"):
    yr = sub.vpf_union.values - sub.vpf_union.mean()
    xr = sub.rain_mm.values - sub.rain_mm.mean()
    # partial out camera means within cell
    if sub.camera_id.nunique() < 2 or xr.std() < 1e-9:
        continue
    Xs = pd.get_dummies(sub.camera_id, drop_first=True).values.astype(float)
    Xs = np.c_[Xs, xr]
    b, _ = ols(sub.vpf_union.values.astype(float), Xs)
    slopes[cell] = b[-1]
s = pd.Series(slopes)
print("per-cell slopes (camera FE within cell):", {k: round(v, 5) for k, v in slopes.items()})
print(f"signs: {int((s>0).sum())} pos / {int((s<0).sum())} neg | mean {s.mean():+.5f} | sd {s.std():.5f}")

#!/usr/bin/env python3
"""Priority 2 (Nov 20-22): traffic archetype clustering.

Reviewer methodology requirements implemented:
  - SHAPE features: FOV-level removed (per-camera z-normalization); hourly profiles
    NaN-aware (zero-frame hours = missing, not zero; 27 Aug cannot masquerade as low
    activity); >20% missing-hours cameras excluded+flagged.
  - Two representations, cross-validated:
      (a) profile space: smoothed (3-point gaussian) z-scored 15-hour profile
      (b) feature-blocks: z-scored mean relative occupancy of am(07-09)/
          mid(10-15)/pm(16-19) blocks
  - Validation: silhouette curve k=2..8 for both, seed stability (ARI over 20 seeds),
    cross-representation agreement (ARI), qualitative inspection (profiles, peaks,
    named example cameras).

Outputs: data/camera_clusters.csv (primary = feature-blocks k=3),
         data/clustering_report.txt, data/archetype_profiles.png
"""
import os

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY_K = int(os.environ.get("K", "3"))
rng = np.random.default_rng(20261116)

df = pd.read_parquet(os.path.join(ROOT, "data/fact_yolo11m.parquet"))
df["camera_id"] = df.camera_id.astype(str)
df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour
day = df[(df.hour >= 6) & (df.hour <= 20)].copy()

info = pd.read_csv(os.path.join(ROOT, "cctv_info.csv"), dtype={"camera_id": str})
info = info.rename(columns=str.lower)
name_of = dict(zip(info.camera_id.astype(str), info["location_en"].fillna(info["location"])))

prof = day.pivot_table(index="camera_id", columns="hour", values="vpf_union", aggfunc="mean")
prof = prof.reindex(columns=range(6, 21))
miss_share = prof.isna().mean(axis=1)
usable = prof[miss_share <= 0.2]
excluded = {c: f"{miss_share[c]:.0%}" for c in prof.index[miss_share > 0.2]}
usable = usable.interpolate(axis=1, limit_direction="both")
cams = list(usable.index)
X = usable.values.astype(float)
k3g = np.array([1, 2, 3, 2, 1], float); k3g /= k3g.sum()
Xs = np.apply_along_axis(lambda r: np.convolve(r, k3g, mode="same"), 1, X)

def zs(M):
    return np.nan_to_num((M - M.mean(1, keepdims=True)) / (M.std(1, keepdims=True) + 1e-9))

Zp = zs(Xs)                                    # profile space
blocks = [range(1, 4), range(4, 10), range(10, 14)]   # col pos = hour-6: 07-09, 10-15, 16-19
Zf = zs(np.array([[Xs[i, list(b)].mean() for b in blocks] for i in range(len(Xs))], float))

lines = [f"cameras profiled: {len(prof)} | usable: {len(usable)} | excluded: {excluded}"]
for tag, Z in [("profile(smoothed)", Zp), ("feature-blocks", Zf)]:
    curve = {}
    for k in range(2, 9):
        lab = KMeans(k, n_init=20, random_state=0).fit_predict(Z)
        curve[k] = silhouette_score(Z, lab)
    labs = [KMeans(PRIMARY_K, n_init=10, random_state=s).fit_predict(Z) for s in range(20)]
    ari = float(np.mean([adjusted_rand_score(labs[0], l) for l in labs[1:]]))
    lines.append(f"{tag}: silhouette " + ", ".join(f"k{k}={v:.3f}" for k, v in curve.items())
                 + f" | seed-ARI@k{PRIMARY_K}={ari:.3f}")
    print(lines[-1])

lab_p = KMeans(PRIMARY_K, n_init=50, random_state=0).fit_predict(Zp)
lab_f = KMeans(PRIMARY_K, n_init=50, random_state=0).fit_predict(Zf)
xari = adjusted_rand_score(lab_p, lab_f)
lines.append(f"cross-representation ARI @k={PRIMARY_K}: {xari:.3f}")
print(lines[-1])

out = pd.DataFrame(index=cams)
out["cluster"] = lab_f
out["cluster_profile"] = lab_p
out["profile_peak_hour"] = usable.idxmax(axis=1).values
out["miss_share"] = miss_share[cams].values
out["location"] = [name_of.get(c, "?") for c in cams]
out.to_csv(os.path.join(ROOT, "data/camera_clusters.csv"))

for rep, lab in [("FEATURE-BLOCKS (primary)", lab_f), ("PROFILE", lab_p)]:
    lines.append(f"\n### {rep}")
    for c in sorted(set(lab)):
        m = usable[lab == c]
        p = m.mean()
        peaks = out.loc[m.index, "profile_peak_hour"].value_counts().head(3).to_dict()
        lines.append(f"cluster {c}: n={len(m)} peak modes {peaks}")
        lines.append("  mean vpf 06-20: " + " ".join(f"{p[h]:.2f}" for h in range(6, 21)))
        for cam in list(m.index)[:4]:
            lines.append(f"  {cam} {name_of.get(cam, '')[:52]}")
rep_txt = "\n".join(lines)
open(os.path.join(ROOT, "data/clustering_report.txt"), "w").write(rep_txt)
print(rep_txt)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
for ax, lab, ttl in [(axes[0], lab_f, f"feature-blocks k={PRIMARY_K}"),
                     (axes[1], lab_p, f"profiles k={PRIMARY_K}")]:
    for c in sorted(set(lab)):
        m = usable[lab == c]
        zz = (m.T - m.mean(axis=1)) / (m.std(axis=1) + 1e-9)
        ax.plot(range(6, 21), zz.values, alpha=0.2, lw=0.7, color=f"C{c}")
        p = m.mean()
        ax.plot(range(6, 21), ((p - p.mean()) / (p.std() + 1e-9)).values, lw=2.5,
                color=f"C{c}", label=f"c{c} (n={len(m)})")
    ax.set_title(ttl); ax.set_xticks(range(6, 21)); ax.grid(alpha=0.3); ax.legend()
axes[0].set_ylabel("z-scored occupancy profile")
for ax in axes:
    ax.set_xlabel("hour")
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "data/archetype_profiles.png"), dpi=120)
print("saved: data/camera_clusters.csv, data/clustering_report.txt, data/archetype_profiles.png")

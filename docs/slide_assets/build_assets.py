"""Build slide-7 definition diagram + Insights-page chart assets for the Canva deck.

Outputs (deck palette, 300 dpi):
  01_occupancy_definition.png    slide 7 replacement figure
  02_insight_archetypes.png      Insights: 3 camera profiles + map + weekend
  03_insight_peak_weekend.png    Insights: hourly curve
  04_insight_rain.png            Insights: rain pooled beta + LOO flips
"""
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = "/home/user01/Project/dsde-project-2026"
OUT = f"{ROOT}/docs/slide_assets"
os.makedirs(OUT, exist_ok=True)

# ---- deck palette (sampled from the Canva deck) -----------------------------
INK = "#14322E"
GREEN = "#185840"
GREEN2 = "#488868"
WHITE = "#FFFFFF"
TEAL = "#00C0C8"
GREY = "#585860"
DARK = "#183030"
ORANGE = "#C4761A"
ORANGE_D = "#8A4E0E"
RED = "#C0392B"

CL = {0: GREEN2, 1: "#A23B72", 2: ORANGE}
NAME = {0: "Morning-peaked", 1: "All-day busy", 2: "Evening-peaked"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.edgecolor": GREY,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": GREY,
    "ytick.color": GREY,
    "figure.facecolor": WHITE,
    "savefig.facecolor": WHITE,
})


def panel(ax, x, y, w, h, edge=GREEN, fill=WHITE, lw=2.0, ls="solid"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.007,rounding_size=0.016",
                                linewidth=lw, edgecolor=edge, facecolor=fill,
                                linestyle=ls, zorder=2))


def arrow(ax, p1, p2, color=GREEN, lw=2.2):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=17,
                                 linewidth=lw, color=color, zorder=1,
                                 shrinkA=2, shrinkB=2))


# =============================================================================
# 01 — occupancy -> congestion score (slide 7 replacement)
# =============================================================================
def asset_definition():
    fig, ax = plt.subplots(figsize=(13.0, 5.4), dpi=300)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    ax.text(0.0, 0.985, "From detections to a comparable score", fontsize=17,
            fontweight="bold", color=INK, va="top")
    ax.text(0.0, 0.875, "Step 1 measures how much of the image is vehicles. "
                        "Step 2 puts that on each camera's own scale.",
            fontsize=10.6, color=GREY, va="top")

    TOP, BOT = 0.775, 0.335
    H = TOP - BOT

    # ---- step 1
    x1, w1 = 0.008, 0.315
    panel(ax, x1, BOT, w1, H, edge=GREEN)
    ax.text(x1 + 0.020, TOP - 0.028, "Step 1  ·  Measure", fontsize=12.2,
            fontweight="bold", color=GREEN, va="top", zorder=3)
    ax.text(x1 + 0.020, TOP - 0.088, "vehicle box area", fontsize=10.4,
            color=INK, va="top", zorder=3)
    ax.text(x1 + 0.020, TOP - 0.128, "÷  image area", fontsize=10.4,
            color=INK, va="top", zorder=3)
    ax.text(x1 + 0.020, TOP - 0.190,
            "Vehicle box area, counted\nonce where boxes overlap.",
            fontsize=9.4, color=GREY, va="top", zorder=3, linespacing=1.5)
    ax.text(x1 + 0.020, BOT + 0.058, "vpf_union", fontsize=10.2, color=GREEN,
            fontweight="bold", family="DejaVu Sans Mono", va="bottom", zorder=3)
    ax.text(x1 + 0.020, BOT + 0.020, "a fraction between 0 and 1",
            fontsize=8.6, color=GREY, va="bottom", zorder=3)

    # ---- step 2
    x2, w2 = 0.392, 0.315
    panel(ax, x2, BOT, w2, H, edge=TEAL)
    ax.text(x2 + 0.020, TOP - 0.028, "Step 2  ·  Put on its own scale",
            fontsize=12.2, fontweight="bold", color="#00727A", va="top", zorder=3)
    ax.text(x2 + 0.020, TOP - 0.088, "vpf  −  this camera's median",
            fontsize=10.2, color=INK, va="top", zorder=3)
    ax.text(x2 + 0.020, TOP - 0.128, "÷  this camera's IQR", fontsize=10.2,
            color=INK, va="top", zorder=3)
    ax.text(x2 + 0.020, TOP - 0.190,
            "Median and IQR from all of\nthis camera's own frames.\nIQR = spread of its middle 50%.",
            fontsize=9.4, color=GREY, va="top", zorder=3, linespacing=1.5)
    ax.text(x2 + 0.020, BOT + 0.058, "congestion_score", fontsize=10.2,
            color="#00727A", fontweight="bold", family="DejaVu Sans Mono",
            va="bottom", zorder=3)
    ax.text(x2 + 0.020, BOT + 0.020, "not bounded — it is a relative index",
            fontsize=8.6, color=GREY, va="bottom", zorder=3)

    arrow(ax, (x1 + w1 + 0.010, BOT + H / 2), (x2 - 0.010, BOT + H / 2))

    # ---- side note (NOT a third stage: no arrow)
    xn, wn = 0.775, 0.216
    panel(ax, xn, BOT, wn, H, edge=GREEN2, fill="#F6F8F6", lw=1.6, ls=(0, (5, 3)))
    ax.text(xn + 0.018, TOP - 0.028, "Why step 2?", fontsize=11.4,
            fontweight="bold", color=GREEN2, va="top", zorder=3)
    ax.text(xn + 0.018, TOP - 0.086,
            "A 6-lane arterial and a\nsmall side street have\nvery different typical\ncoverage, so raw vpf\n"
            "would compare roads\nrather than traffic.",
            fontsize=9.0, color=DARK, va="top", zorder=3, linespacing=1.5)

    # ---- reading strip
    ys, hs = 0.055, 0.235
    ax.add_patch(FancyBboxPatch((0.008, ys), 0.983, hs,
                                boxstyle="round,pad=0.006,rounding_size=0.014",
                                linewidth=1.6, edgecolor=ORANGE,
                                facecolor="#FDF1E3", zorder=2))
    ax.text(0.026, ys + hs - 0.028, "How to read it", fontsize=10.6,
            fontweight="bold", color=ORANGE_D, va="top", zorder=3)
    ax.text(0.026, ys + hs - 0.090,
            "0 = this camera's typical frame      +1 = one IQR busier than usual      "
            "−1 = one IQR quieter",
            fontsize=9.7, color=DARK, va="top", zorder=3)
    ax.text(0.026, ys + hs - 0.152,
            "It is how unusually busy each camera is — not an absolute traffic level, "
            "a vehicle count, or a fraction of the image.",
            fontsize=9.7, color=DARK, va="top", zorder=3)

    fig.savefig(f"{OUT}/01_occupancy_definition.png",
                bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


# =============================================================================
# 02 — three archetypes + camera map + weekend ratio
# =============================================================================
def asset_archetypes():
    facts = pd.read_parquet(f"{ROOT}/data/fact_yolo11m.parquet")
    facts["ts"] = pd.to_datetime(facts["timestamp"])
    facts["hour"] = facts.ts.dt.hour
    facts["camera_id"] = facts.camera_id.astype(str)
    cl = pd.read_csv(f"{ROOT}/data/camera_clusters.csv").rename(
        columns={"Unnamed: 0": "camera_id"})
    cl["camera_id"] = cl.camera_id.astype(str)
    info = pd.read_csv(f"{ROOT}/cctv_info.csv", dtype=str)

    win = facts[(facts.hour >= 6) & (facts.hour <= 20)]
    cam_h = win.groupby(["camera_id", "hour"]).vpf_union.mean().reset_index()
    cam_h = cam_h.merge(cl[["camera_id", "cluster"]], on="camera_id")

    fig = plt.figure(figsize=(13.2, 5.6), dpi=300)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.40, 0.92, 0.92],
                          left=0.052, right=0.988, top=0.795, bottom=0.135,
                          wspace=0.24)

    # --- panel A: profiles
    ax = fig.add_subplot(gs[0, 0])
    for k in sorted(cam_h.cluster.unique()):
        sub = cam_h[cam_h.cluster == k]
        for _, g in list(sub.groupby("camera_id"))[:30]:
            ax.plot(g.hour, g.vpf_union, color=CL[k], lw=0.45, alpha=0.22, zorder=2)
    for k in sorted(cam_h.cluster.unique()):
        prof = cam_h[cam_h.cluster == k].groupby("hour").vpf_union.mean()
        ax.plot(prof.index, prof.values, color=CL[k], lw=2.8, zorder=4,
                label=f"{NAME[k]}  n={(cl.cluster == k).sum()}")
    ax.set_xlabel("hour of day")
    ax.set_ylabel("occupancy  (vehicle area ÷ image)")
    ax.set_xticks(range(6, 21, 2))
    ax.set_xlim(6, 20)
    ax.legend(frameon=True, facecolor=WHITE, edgecolor="#DDDDDD", framealpha=1.0,
              fontsize=9.2, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.16),
              handlelength=1.6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Three daily shapes", fontsize=12.6, fontweight="bold",
                 color=INK, loc="left", pad=9)

    # --- panel B: map
    ax2 = fig.add_subplot(gs[0, 1])
    m = info.merge(cl[["camera_id", "cluster"]], on="camera_id")
    m["latitude"] = m.latitude.astype(float)
    m["longitude"] = m.longitude.astype(float)
    for k in sorted(m.cluster.unique()):
        s = m[m.cluster == k]
        ax2.scatter(s.longitude, s.latitude, s=46, c=CL[k], edgecolor=WHITE,
                    linewidth=0.7, zorder=3)
    ax2.set_xlabel("longitude")
    ax2.set_ylabel("latitude")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.set_title("Spread across Bangkok", fontsize=12.6, fontweight="bold",
                  color=INK, loc="left", pad=9)
    ax2.tick_params(labelsize=8)

    # --- panel C: weekend ratio
    ax3 = fig.add_subplot(gs[0, 2])
    facts["dow"] = facts.ts.dt.day_name().str[:3]
    facts["daytype"] = facts.dow.isin(["Sat", "Sun"]).map({True: "we", False: "wd"})
    ww = facts.groupby(["camera_id", "daytype"]).vpf_union.mean().unstack()
    ww["ratio"] = ww["we"] / ww["wd"]
    ww = ww.reset_index().merge(cl[["camera_id", "cluster"]], on="camera_id")
    med = ww.groupby("cluster").ratio.median()
    low = ww.groupby("cluster").ratio.apply(lambda s: int((s < 1).sum()))
    n = ww.groupby("cluster").ratio.size()
    ks = list(med.index)
    ax3.bar(range(len(ks)), [med[k] for k in ks], color=[CL[k] for k in ks],
            width=0.60, zorder=3)
    ax3.axhline(1.0, color=RED, lw=1.3, ls="--", zorder=2)
    ax3.text(len(ks) - 0.45, 1.012, "parity", fontsize=8.2, color=RED,
             ha="right", va="bottom")
    for i, k in enumerate(ks):
        ax3.text(i, med[k] + 0.028, f"{med[k]:.2f}", ha="center", va="bottom",
                 fontsize=11, fontweight="bold", color=INK)
        ax3.text(i, 0.035, f"{low[k]}/{n[k]} lower", ha="center", va="bottom",
                 fontsize=8.2, color=GREY)
    ax3.set_xticks(range(len(ks)))
    ax3.set_xticklabels(["Morning", "All-day", "Evening"], fontsize=9.0)
    ax3.set_ylim(0, 1.16)
    ax3.set_ylabel("weekend ÷ weekday")
    ax3.spines[["top", "right"]].set_visible(False)
    ax3.set_title("Weekend is quieter", fontsize=12.6, fontweight="bold",
                  color=INK, loc="left", pad=9)

    fig.savefig(f"{OUT}/02_insight_archetypes.png",
                bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


# =============================================================================
# 03 — hourly network curve
# =============================================================================
def asset_peak():
    facts = pd.read_parquet(f"{ROOT}/data/fact_yolo11m.parquet")
    facts["ts"] = pd.to_datetime(facts["timestamp"])
    facts["hour"] = facts.ts.dt.hour
    facts["camera_id"] = facts.camera_id.astype(str)

    win = facts[(facts.hour >= 6) & (facts.hour <= 20)]
    cam_h = win.groupby(["camera_id", "hour"]).vpf_union.mean().reset_index()
    curve = cam_h.groupby("hour").vpf_union.mean()

    fig, ax = plt.subplots(figsize=(11.4, 4.6), dpi=300)
    ax.bar(curve.index, curve.values, color=GREEN2, width=0.70, zorder=3)
    ax.bar([17], [curve.loc[17]], color=RED, width=0.70, zorder=4)
    ax.annotate(f"17:00\n{curve.loc[17]:.3f}", xy=(17, curve.loc[17]),
                xytext=(17.9, curve.loc[17] + 0.004), ha="left", va="center",
                fontsize=11, fontweight="bold", color=RED)
    ax.annotate(f"06:00  {curve.loc[6]:.3f}", xy=(6, curve.loc[6]),
                xytext=(6.0, curve.loc[6] + 0.030), ha="left", va="bottom",
                fontsize=9.4, color=GREY)
    ax.set_xticks(range(6, 21))
    ax.set_xlim(5.3, 21.0)
    ax.set_ylim(0, curve.max() * 1.30)
    ax.set_xlabel("hour of day  ·  Bangkok, 25–31 Aug 2026")
    ax.set_ylabel("mean occupancy")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("The network peaks at 17:00", fontsize=13.4, fontweight="bold",
                 color=INK, loc="left", pad=11)
    ax.text(0.0, -0.27, "Per-camera hourly mean, then averaged over the 100 cameras. "
                        "Absolute occupancy level, not the z-scored index.",
            transform=ax.transAxes, fontsize=8.5, color=GREY, va="top")
    fig.savefig(f"{OUT}/03_insight_peak_weekend.png",
                bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


# =============================================================================
# 04 — rain: pooled beta + LOO flips
# =============================================================================
def asset_rain():
    txt = open(f"{ROOT}/data/rain_diagnostics_v2_output.txt").read()
    rows = []
    for line in txt.splitlines():
        line = line.strip()
        if "beta=" not in line or "t=" not in line:
            continue
        mb = re.search(r"beta=([+-]?[\d.]+)", line)
        mt = re.search(r"t=([+-]?[\d.]+)", line)
        if not (mb and mt):
            continue
        if line.startswith("drop "):
            rows.append((line.split(":")[0].replace("drop ", "").strip(),
                         float(mb.group(1)), float(mt.group(1)), "LOO"))
        elif "B-all HOURLY" in line:
            rows.append(("primary", float(mb.group(1)), float(mt.group(1)), "primary"))

    fig, ax = plt.subplots(figsize=(12.0, 4.8), dpi=300)
    labels = [r[0] for r in rows]
    betas = [r[1] for r in rows]
    kinds = [r[3] for r in rows]

    # separate the cell block from the date block with a divider
    x = list(range(len(rows)))
    n_cells = sum(1 for r in rows if "." in r[0] and r[0] != "primary")

    cols = []
    for b, k in zip(betas, kinds):
        if b > 0:
            cols.append(RED)
        elif k == "primary":
            cols.append(GREEN)
        else:
            cols.append(GREEN2)

    ax.bar(x, betas, color=cols, width=0.64, zorder=3)
    ax.axhline(0, color=INK, lw=1.3, zorder=4)
    if n_cells:
        # index 0 is the primary spec, indices 1..n_cells are the cell drops,
        # so the divider sits after index n_cells (i.e. at n_cells + 0.5).
        ax.axvline(n_cells + 0.5, color="#BBBBBB", lw=1.0, ls=":", zorder=2)
        tr = ax.get_xaxis_transform()          # x in data units, y in axes fraction
        ax.text(n_cells / 2, 0.955, "leave one weather CELL out",
                transform=tr, ha="center", va="top", fontsize=8.6,
                color=GREY, fontweight="bold")
        ax.text(n_cells + 1 + (len(rows) - n_cells - 1) / 2, 0.955,
                "leave one DATE out", transform=tr, ha="center", va="top",
                fontsize=8.6, color=GREY, fontweight="bold")

    pretty = []
    for l in labels:
        if l == "primary":
            pretty.append("primary\nB-all hourly")
        elif l.startswith("2026-"):
            pretty.append(l[-2:] + " Aug")
        else:
            pretty.append(l.replace("_", "\n"))
    ax.set_xticks(x)
    ax.set_xticklabels(pretty, fontsize=6.9)
    ax.set_ylabel("β   (per +1 mm/h rain)")
    ax.set_ylim(min(betas) * 1.55, max(betas) * 2.6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Rain association is unstable — two drops flip its sign",
                 fontsize=13.2, fontweight="bold", color=INK, loc="left", pad=11)
    ax.text(0.0, -0.40,
            "Dark green = primary specification, light green = leave-one-out.  "
            "Red = sign reverses.  |t| < 1.8 in every row, so this is reported as "
            "an undetermined association, never as an effect size.",
            transform=ax.transAxes, fontsize=8.3, color=GREY, va="top")
    fig.savefig(f"{OUT}/04_insight_rain.png", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)
    return rows


if __name__ == "__main__":
    asset_definition(); print("01 ok")
    asset_archetypes(); print("02 ok")
    asset_peak(); print("03 ok")
    rows = asset_rain(); print("04 ok —", len(rows), "bars")

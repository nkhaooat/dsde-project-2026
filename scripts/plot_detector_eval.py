"""Figure: per-class precision/recall by stratum from the blind eval labels."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

conf = pd.read_csv(os.path.join(DATA, "detector_eval_confusion.csv"))
classes = ["car", "bus", "truck", "motorcycle"]
strata = ["dry_daylight", "wet_daylight", "high_density", "lowlight"]
colors = {"dry_daylight": "#2E86AB", "wet_daylight": "#1F8A70",
          "high_density": "#A23B72", "lowlight": "#F18F01"}

fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
for ax, metric in zip(axes, ["precision", "recall"]):
    width = 0.19
    for i, st in enumerate(strata):
        vals = []
        for cls in classes:
            row = conf[(conf.cls == cls) & (conf.stratum == st)]
            vals.append(float(row[metric].iloc[0]) if len(row) else float("nan"))
        # NaN (undefined: no positives, or no predictions) -> draw a thin grey
        # "n/a" stub so it is visibly distinct from a genuine 0.0
        plot_vals = [0 if v != v else v for v in vals]
        xs = [j + (i - 1.5) * width for j in range(len(classes))]
        bars = ax.bar(xs, plot_vals, width, label=st, color=colors[st], alpha=0.9)
        for b, v, x in zip(bars, vals, xs):
            if v != v:  # undefined
                ax.add_patch(plt.Rectangle((x - width / 2, 0.0), width, 0.035,
                                           facecolor="none", edgecolor="#555",
                                           hatch="////", linewidth=0.6))
                ax.text(x, 0.055, "n/a", ha="center", va="bottom", fontsize=6.5,
                        color="#555")
            elif v == 0:  # genuine zero — mark it, a zero-height bar is invisible
                ax.plot([x - width / 2, x + width / 2], [0.008, 0.008],
                        color=colors[st], lw=2.4, solid_capstyle="butt")
                ax.text(x, 0.055, "0", ha="center", va="bottom", fontsize=6.5,
                        color=colors[st])
    ax.set_xticks(range(len(classes)))
    ax.set_xticklabels(classes)
    ax.set_title(f"{metric.capitalize()} (presence/absence, n=25 per cell)")
    ax.set_ylim(0, 1.05)
    ax.grid(axis="y", alpha=0.25)
    ax.axhline(1.0, color="#999", lw=0.7, ls=":")

axes[0].set_ylabel("rate")
axes[0].legend(fontsize=8, ncol=2, frameon=False)
fig.suptitle("YOLO11m detector vs blind hand labels — hatched = undefined (no positives or no predictions)",
             fontsize=11)
fig.tight_layout()
out = os.path.join(DATA, "detector_eval_precision_recall.png")
fig.savefig(out, dpi=150)
print("wrote", out)

# second figure: the class-confusion story (surplus trucks per frame vs true truck presence)
key = pd.read_csv(os.path.join(DATA, "eval_key.csv"), dtype={"camera_id": str})
lab = pd.read_csv("/home/user01/Documents/eval_package/eval_labeling_sheet.csv",
                  encoding="utf-8-sig")
df = lab.merge(key, on=["eval_id", "stratum"])
df["truck_true"] = df.n_truck_true.astype(str).str.lower().eq("true")

fig2, ax = plt.subplots(figsize=(6.4, 4.2))
for flag, colour, labl in [(True, "#1F8A70", "labeler sees a truck"),
                           (False, "#C0392B", "labeler sees NO truck")]:
    s = df[df.truck_true == flag]
    ax.scatter(s.m_car, s.m_truck, s=46, alpha=0.8, color=colour, label=labl,
               edgecolor="white", linewidth=0.5)
ax.set_xlabel("model car count in frame")
ax.set_ylabel("model truck count in frame")
ax.set_title("Truck predictions where the labeler saw no truck\n"
             "(44 frames, 99 surplus 'trucks' — all on frames that do contain cars)")
ax.legend(frameon=False, fontsize=9)
ax.grid(alpha=0.25)
fig2.tight_layout()
out2 = os.path.join(DATA, "detector_eval_truck_confusion.png")
fig2.savefig(out2, dpi=150)
print("wrote", out2)

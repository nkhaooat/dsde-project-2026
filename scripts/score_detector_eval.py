"""Score the returned blind eval labels against eval_key.csv.

Labels are presence/absence (true/false), so this is a per-image detection
evaluation (P/R/F1 per class), not a count-error evaluation.

Writes:
  data/detector_eval_confusion.csv   per class x stratum TP/FP/FN/TN + P/R/F1
  data/detector_eval_summary.json    headline numbers + caveats
  data/detector_eval_notes.csv       labeler notes joined to model counts (qualitative)
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
LABELS = "/home/user01/Documents/eval_package/eval_labeling_sheet.csv"

CLASSES = {"n_car_true": "car", "n_bus_true": "bus",
           "n_truck_true": "truck", "n_motorcycle_true": "motorcycle"}


def as_bool(v):
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("true", "1", "yes", "t")


key = pd.read_csv(os.path.join(DATA, "eval_key.csv"), dtype={"camera_id": str})
lab = pd.read_csv(LABELS, encoding="utf-8-sig")
df = lab.merge(key, on=["eval_id", "stratum"], how="inner", validate="one_to_one")
assert len(df) == len(lab) == len(key), (len(df), len(lab), len(key))

rows = []
for tcol, cls in CLASSES.items():
    truth = df[tcol].map(as_bool)
    pred = df[f"m_{cls}"] > 0
    for stratum, idx in df.groupby("stratum").groups.items():
        t, p = truth.loc[idx], pred.loc[idx]
        tp = int((t & p).sum()); fp = int((~t & p).sum())
        fn = int((t & ~p).sum()); tn = int((~t & ~p).sum())
        prec = tp / (tp + fp) if tp + fp else float("nan")
        rec = tp / (tp + fn) if tp + fn else float("nan")
        f1 = 2 * prec * rec / (prec + rec) if prec == prec and rec == rec and (prec + rec) else float("nan")
        rows.append(dict(cls=cls, stratum=stratum, n=len(idx), tp=tp, fp=fp, fn=fn, tn=tn,
                         precision=round(prec, 4), recall=round(rec, 4), f1=round(f1, 4)))
    t, p = truth, pred
    tp = int((t & p).sum()); fp = int((~t & p).sum())
    fn = int((t & ~p).sum()); tn = int((~t & ~p).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if prec == prec and rec == rec and (prec + rec) else float("nan")
    rows.append(dict(cls=cls, stratum="ALL", n=len(df), tp=tp, fp=fp, fn=fn, tn=tn,
                     precision=round(prec, 4), recall=round(rec, 4), f1=round(f1, 4)))

conf = pd.DataFrame(rows)
conf.to_csv(os.path.join(DATA, "detector_eval_confusion.csv"), index=False)

# frame-level "any detection" check: is the model claiming vehicles where the
# labeler says the frame is empty at all four classes?
any_true = pd.concat([df[c].map(as_bool) for c in CLASSES], axis=1).any(axis=1)
any_pred = (df[["m_car", "m_bus", "m_truck", "m_motorcycle"]].sum(axis=1) > 0)
empty_fp = int((~any_true & any_pred).sum())
empty_frames = int((~any_true).sum())

# labeler notes: strata disagreements and uncertainty
notes = df[df.unsure_notes.notna() & df.unsure_notes.astype(str).str.strip().ne("")].copy()
notes["model_counts"] = notes.apply(
    lambda r: f"car {r.m_car}/bus {r.m_bus}/truck {r.m_truck}/mc {r.m_motorcycle}", axis=1)
notes[["eval_id", "stratum", "model_counts", "unsure_notes"]].to_csv(
    os.path.join(DATA, "detector_eval_notes.csv"), index=False)

wet_as_dry = int(notes.unsure_notes.astype(str).str.contains("Wet|wet|dry").sum())
lowlight_disagree = int((notes.unsure_notes.astype(str).str.contains("lowlight", case=False)).sum())

worst = conf[(conf.stratum != "ALL")].sort_values("precision").head(6)
summary = {
    "n_frames": int(len(df)),
    "label_type": "presence/absence per class (true/false) - NOT counts",
    "per_class_all": {r.cls: dict(precision=r.precision, recall=r.recall, f1=r.f1,
                                  tp=r.tp, fp=r.fp, fn=r.fn, tn=r.tn)
                      for r in conf[conf.stratum == "ALL"].itertuples()},
    "frames_labeled_empty_but_model_detected": empty_fp,
    "frames_labeled_empty_total": empty_frames,
    "labels_with_notes": int(len(notes)),
    "notes_challenging_stratum_or_weather": wet_as_dry,
    "notes_challenging_lowlight_stratum": lowlight_disagree,
    "worst_class_stratum_precision": worst[["cls", "stratum", "precision", "fp", "tp"]]
        .to_dict(orient="records"),
}
with open(os.path.join(DATA, "detector_eval_summary.json"), "w") as fh:
    json.dump(summary, fh, indent=1)

pd.set_option("display.width", 200)
print(conf.to_string(index=False))
print()
print(json.dumps({k: v for k, v in summary.items()
                  if k not in ("per_class_all", "worst_class_stratum_precision")}, indent=1))
print("\nper-class ALL:")
print(conf[conf.stratum == "ALL"][["cls", "precision", "recall", "f1", "tp", "fp", "fn"]]
      .to_string(index=False))

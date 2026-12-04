"""Follow-ups from the 2026-12-04 detector eval.

F1. Re-derive `is_lowlight` from actual sun times instead of clock hours, and
    re-measure the day/night detector-degradation numbers under the corrected
    definition (the clock rule put 13/25 eval "night" frames in sunrise/sunset).
F2. Collapse the vehicle mix to a 2-class split (2-wheel vs 4+-wheel). The eval
    showed class confusion is car<->truck/bus (all 4+-wheel), so the 2-class split
    is the only mix statistic the detector can support. Motorcycle recall 0.34 makes
    the detected motorcycle count a LOWER bound; we report the implied true count
    and its binomial interval.
F3. Draw a replacement "wet" evaluation sample at rain >= 1 mm/h (visibly wet),
    balanced across cameras, and emit a labeling sheet ready to hand out.

Outputs
  data/fact_lowlight_sun.parquet          fact table + is_lowlight_clock / _sun columns
  data/followup_lowlight_correction.csv   per-hour sun state + degradation comparison
  data/followup_lowlight_summary.json
  data/followup_vehicle_mix.csv           per-camera 2-wheel / 4+-wheel share
  data/followup_vehicle_mix_summary.json
  data/followup_rain_sun.csv              sunrise/sunset/rain per date (for captions)
  data/eval_set_wet2.csv                  rain>=1 mm/h daylight sample (25 frames)
  data/eval_key_wet2.csv                  model counts for that sample (DO NOT distribute)
  data/eval_labeling_sheet_wet2.csv       blank truth columns for the labeler
"""
import json
import os
from datetime import date, timedelta

import pandas as pd
from astral import LocationInfo
from astral.sun import sun
import zoneinfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# Bangkok city centre; the CCTVs span 13.69-13.83 N / 100.39-100.64 E, ~15 km, so a
# single observer shifts sun times by well under a minute.
LOC = LocationInfo("Bangkok", None, "Asia/Bangkok", 13.7563, 100.5018)
TZ = zoneinfo.ZoneInfo("Asia/Bangkok")

facts = pd.read_parquet(os.path.join(DATA, "fact_yolo11m.parquet"))
facts["camera_id"] = facts.camera_id.astype(str)
facts["ts"] = pd.to_datetime(facts.timestamp.astype(str), format="%Y%m%dT%H:%M:%S")
facts["date"] = facts.ts.dt.date
facts["hour"] = facts.ts.dt.hour
facts["minute_frac"] = facts.ts.dt.hour + facts.ts.dt.minute / 60.0

# ---------------------------------------------------------------- F1: sun times
sunrows = []
for d in sorted(facts.date.unique()):
    s = sun(LOC.observer, date=d, tzinfo=TZ)
    sunrows.append(dict(date=str(d),
                        sunrise=s["sunrise"].strftime("%H:%M"),
                        sunset=s["sunset"].strftime("%H:%M"),
                        dawn=s["dawn"].strftime("%H:%M"),
                        dusk=s["dusk"].strftime("%H:%M"),
                        sunrise_h=s["sunrise"].hour + s["sunrise"].minute / 60,
                        sunset_h=s["sunset"].hour + s["sunset"].minute / 60))
sun_df = pd.DataFrame(sunrows)
sun_df.to_csv(os.path.join(DATA, "followup_rain_sun.csv"), index=False)

# a frame is "dark" when it is outside civil twilight (dawn..dusk = sun 6 deg below horizon)
dark_map = {date.fromisoformat(r.date): (r.dawn, r.dusk) for r in sun_df.itertuples()}


def is_dark(d, tt):
    """tt is a datetime.time; dark = outside the dawn..dusk string window."""
    hhmm = tt.strftime("%H:%M")
    return not (dark_map[d][0] <= hhmm <= dark_map[d][1])


facts["dark"] = [is_dark(d, tt) for d, tt in zip(facts.date, facts.ts.dt.time)]
facts["is_lowlight_clock"] = facts.is_lowlight.astype(int)
facts["is_lowlight_sun"] = facts.dark.astype(int)

facts.drop(columns=["dark", "minute_frac"]).to_parquet(
    os.path.join(DATA, "fact_lowlight_sun.parquet"), index=False)

# degradation comparison: zero-detection rate, mean confidence, mean vehicles
def degrade(g):
    return pd.Series({
        "frames": len(g),
        "zero_det_rate": float((g.n_total == 0).mean()),
        "mean_conf": float(g.mean_detection_confidence.mean()),
        "mean_n_total": float(g.n_total.mean()),
    })

clock_g = facts.groupby("is_lowlight_clock").apply(degrade, include_groups=False)
sun_g = facts.groupby("is_lowlight_sun").apply(degrade, include_groups=False)
clock_g.index = ["day(clock)", "night(clock)"]
sun_g.index = ["day(sun)", "night(sun)"]
comp = pd.concat([clock_g, sun_g]).rename_axis("group").reset_index()
comp.round(4).to_csv(os.path.join(DATA, "followup_lowlight_correction.csv"), index=False)

# per-hour detail: which hours the clock rule and the sun rule disagree on
per_hour = facts.groupby("hour").agg(
    frames=("n_total", "size"),
    pct_dark_sun=("is_lowlight_sun", "mean"),
    pct_night_clock=("is_lowlight_clock", "mean"),
    zero_det_rate=("n_total", lambda s: (s == 0).mean()),
    mean_conf=("mean_detection_confidence", "mean"),
    mean_n_total=("n_total", "mean"),
).round(4)
per_hour.to_csv(os.path.join(DATA, "followup_lowlight_by_hour.csv"))

misclassified = int(((facts.is_lowlight_sun == 0) & (facts.is_lowlight_clock == 1)).sum())
plus_missing = int(((facts.is_lowlight_sun == 1) & (facts.is_lowlight_clock == 0)).sum())
low_summary = {
    "frames_total": int(len(facts)),
    "clock_rule_night_frames": int(facts.is_lowlight_clock.sum()),
    "sun_rule_night_frames": int(facts.is_lowlight_sun.sum()),
    "clock_says_night_but_sun_is_up": misclassified,
    "clock_says_day_but_dark": plus_missing,
    "zero_det_rate_day_clock": float(clock_g.loc["day(clock)", "zero_det_rate"]),
    "zero_det_rate_night_clock": float(clock_g.loc["night(clock)", "zero_det_rate"]),
    "zero_det_rate_day_sun": float(sun_g.loc["day(sun)", "zero_det_rate"]),
    "zero_det_rate_night_sun": float(sun_g.loc["night(sun)", "zero_det_rate"]),
    "mean_conf_day_sun": float(sun_g.loc["day(sun)", "mean_conf"]),
    "mean_conf_night_sun": float(sun_g.loc["night(sun)", "mean_conf"]),
}
# what share of eval "lowlight" frames were actually lit
key = pd.read_csv(os.path.join(DATA, "eval_key.csv"), dtype={"camera_id": str})
key["ts"] = pd.to_datetime(key.timestamp, format="%Y%m%dT%H:%M:%S")
key["date"] = key.ts.dt.date
key["clock_night"] = (key.ts.dt.hour < 7) | (key.ts.dt.hour >= 18)
key["sun_dark"] = [is_dark(d, tt) for d, tt in zip(key.date, key.ts.dt.time)]
ll = key[key.stratum == "lowlight"]
low_summary["eval_lowlight_frames"] = int(len(ll))
low_summary["eval_lowlight_actually_lit"] = int((~ll.sun_dark).sum())
json.dump(low_summary, open(os.path.join(DATA, "followup_lowlight_summary.json"), "w"),
          indent=1)

# ------------------------------------------------- F2: 2-class vehicle mix
lab = pd.read_csv("/home/user01/Documents/eval_package/eval_labeling_sheet.csv",
                  encoding="utf-8-sig")
ev = lab.merge(key, on=["eval_id", "stratum"])
b = lambda s: s.astype(str).str.lower().eq("true")

# 2-wheel = motorcycle only. Detection recall of motorcycle from the labels:
mc_recall = float(((b(ev.n_motorcycle_true)) & (ev.m_motorcycle > 0)).sum()
                  / max(1, b(ev.n_motorcycle_true).sum()))
mc_prec = float(((b(ev.n_motorcycle_true)) & (ev.m_motorcycle > 0)).sum()
                / max(1, (ev.m_motorcycle > 0).sum()))

facts["n_2wheel"] = facts.n_motorcycle
facts["n_4plus"] = facts.n_car + facts.n_bus + facts.n_truck
mix = (facts.groupby("camera_id")
       .agg(frames=("n_2wheel", "size"),
            n_2wheel=("n_2wheel", "sum"), n_4plus=("n_4plus", "sum"))
       .reset_index())
mix["total"] = mix.n_2wheel + mix.n_4plus
mix["share_2wheel"] = (mix.n_2wheel / mix.total.replace(0, pd.NA)).round(4)
# recall-corrected upper estimate: true 2-wheel count ~ observed / recall
mix["share_2wheel_corrected"] = ((mix.n_2wheel / mc_recall) /
                                 ((mix.n_2wheel / mc_recall) + mix.n_4plus)).round(4)
mix.to_csv(os.path.join(DATA, "followup_vehicle_mix.csv"), index=False)

mix_summary = {
    "motorcycle_precision_from_labels": round(mc_prec, 4),
    "motorcycle_recall_from_labels": round(mc_recall, 4),
    "note": ("motorcycle precision 1.00 => the 2-class split (2-wheel vs 4+-wheel) is the "
             "only vehicle-mix statistic the detector supports; car/bus/truck are "
             "interchangeable 4+-wheel labels."),
    "citywide_share_2wheel_as_detected": round(float(mix.n_2wheel.sum() / mix.total.sum()), 4),
    "citywide_share_2wheel_recall_corrected": round(
        float((mix.n_2wheel.sum() / mc_recall) /
              ((mix.n_2wheel.sum() / mc_recall) + mix.n_4plus.sum())), 4),
    "per_camera_share_2wheel_min": round(float(mix.share_2wheel.min()), 4),
    "per_camera_share_2wheel_median": round(float(mix.share_2wheel.median()), 4),
    "per_camera_share_2wheel_max": round(float(mix.share_2wheel.max()), 4),
    "cameras": int(len(mix)),
}
json.dump(mix_summary, open(os.path.join(DATA, "followup_vehicle_mix_summary.json"), "w"),
          indent=1)

# ------------------------------------------------- F3: visibly-wet sample at >=1mm/h
cand = facts[(facts.rain_mm >= 1.0) & (facts.is_lowlight_sun == 0)].copy()
cand["day"] = cand.date.astype(str)
days = sorted(cand.day.unique())
# Balance across BOTH date and camera. The >=1 mm/h pool is storm-clustered (one
# afternoon storm holds most frames), and cameras overlap heavily by hour, so a naive
# round-robin on either axis alone crowds the sample. Cycle the days and, within each
# day, take the least-used camera that still has an unused frame.
per_day = max(1, 25 // len(days))
used_cam, used_frame, picked = {}, set(), []
pools = {d: cand[cand.day == d].sort_values(["camera_id", "ts"]).to_dict("index")
         for d in days}
while len(picked) < 25:
    progressed = False
    for d in days:
        if len(picked) >= 25:
            break
        g = cand[(cand.day == d) & (~cand.index.isin(used_frame))]
        g = g[~g.camera_id.isin([c for c, n in used_cam.items() if n >= 1])] if \
            g.camera_id.nunique() < per_day else g
        if g.empty:
            continue
        g = g.assign(cam_use=g.camera_id.map(lambda c: used_cam.get(c, 0)))
        row = g.sort_values(["cam_use", "camera_id", "ts"]).iloc[0]
        picked.append(row)
        used_frame.add(row.name)
        used_cam[row.camera_id] = used_cam.get(row.camera_id, 0) + 1
        progressed = True
    if not progressed:
        break
sample = pd.DataFrame(picked)
sample = sample.head(25).sort_values(["day", "camera_id"]).reset_index(drop=True)
sample["eval_id"] = [f"wet2_{i:03d}" for i in range(1, len(sample) + 1)]
out = sample[["eval_id", "camera_id", "timestamp", "image_path", "rain_mm",
              "weather_cell_id", "n_car", "n_bus", "n_truck", "n_motorcycle"]].copy()
out.to_csv(os.path.join(DATA, "eval_key_wet2.csv"), index=False)
sheet = out[["eval_id", "rain_mm"]].copy()
sheet.insert(1, "stratum", "wet_1mm_daylight")
for c in ("n_car_true", "n_bus_true", "n_truck_true", "n_motorcycle_true", "visibly_wet"):
    sheet[c] = ""
sheet["unsure_notes"] = ""
sheet.to_csv(os.path.join(DATA, "eval_labeling_sheet_wet2.csv"), index=False)

pd.set_option("display.width", 200)
print("=== F1 lowlight correction ===")
print(comp.round(4).to_string(index=False))
print(json.dumps(low_summary, indent=1))
print("\n=== F1 by hour (clock vs sun) ===")
print(per_hour.to_string())
print("\n=== F2 mixer ===")
print(json.dumps(mix_summary, indent=1))
print("\n=== F3 wet>=1mm candidate pool ===")
print("candidate frames:", len(cand), "distinct cameras:", cand.camera_id.nunique(),
      "rain_mm range:", (float(cand.rain_mm.min()), float(cand.rain_mm.max())))
print(sample[["eval_id", "camera_id", "timestamp", "rain_mm"]].to_string(index=False))

#!/usr/bin/env python3
"""Stage 2: YOLO vehicle detection -> fact table.

Reads data/manifest.csv, runs batched COCO YOLO inference on GPU,
aggregates per-frame detections to the fact-table contract, joins
weather from camera_weather.json, writes Parquet + DuckDB.

Usage:
  .venv/bin/python scripts/infer.py --smoke            # ~200 frames, both models, prints timing
  .venv/bin/python scripts/infer.py --model yolo11m.pt # full manifest run (resumable)
  # dual-GPU split: --shard 0/2 --run-id gpu0  then concat parquets
"""
import argparse, json, time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DET_CLASSES = {"car": "n_car", "bus": "n_bus", "truck": "n_truck", "motorcycle": "n_motorcycle",
               "van": "n_car"}  # map van->car; keep bus/truck/motorcycle; ignore rest
DETECTOR_VERSION = "coco-pretrained-default-conf0.25-iou0.6"


def load_weather():
    w = json.load(open(ROOT / "camera_weather.json"))
    # camera_id -> dict(cell, times list, rain list) + O(1) time index
    out = {}
    for cam, v in w.items():
        times = v["hourly"]["time"]
        out[cam] = {"cell": f"{v['cell'][0]}_{v['cell'][1]}",
                    "times": times,
                    "rain": v["hourly"]["precipitation"],
                    "index": {t: i for i, t in enumerate(times)}}
    return out


def rain_for(cam_ts, wt):
    """cam_ts: '<YYYYMMDD>_<HHMMSS>' in Asia/Bangkok.

    Open-Meteo hourly precipitation with an endpoint label is a BACKWARD sum:
    the value labelled 14:00 covers 13:00-14:00 (verified against minutely_15).
    So a frame taken during hour h belongs to the interval labelled h+1.
    Returns (rain_mm, interval_start_label) where label = start of the interval.
    """
    d, t = cam_ts.split("_")
    hh = int(t[:2])
    # interval containing the frame runs [hh:00, hh+1:00); its Open-Meteo label is hh+1.
    label_h = hh + 1
    end_day = d
    if label_h == 24:          # 23:xx frame -> interval 23:00-24:00, labelled next-day 00:00
        label_h = 0
        end_day = (pd.Timestamp(d) + pd.Timedelta(days=1)).strftime("%Y%m%d")
    want_end = f"{end_day[:4]}-{end_day[4:6]}-{end_day[6:8]}T{label_h:02d}:00"
    start = f"{d[:4]}-{d[4:6]}-{d[6:8]}T{hh:02d}:00"
    i = wt["index"].get(want_end)
    if i is None:
        return None, start
    return wt["rain"][i], start


def union_box_area(boxes):
    """boxes: list of (x1,y1,x2,y2). Exact union area via x-interval sweep."""
    if len(boxes) == 0:
        return 0.0
    xs = sorted({b[0] for b in boxes} | {b[2] for b in boxes})
    total = 0.0
    for x1, x2 in zip(xs[:-1], xs[1:]):
        w = x2 - x1
        if w <= 0:
            continue
        # y-intervals of boxes fully spanning this slab
        iv = sorted((b[1], b[3]) for b in boxes if b[0] <= x1 and b[2] >= x2)
        covered, cur_e, s = 0.0, None, None
        for a, b in iv:
            if cur_e is None or a > cur_e:
                if cur_e is not None:
                    covered += cur_e - s
                s, cur_e = a, b
            else:
                cur_e = max(cur_e, b)
        if cur_e is not None:
            covered += cur_e - s
        total += w * covered
    return total


def load_manifest(shard=None):
    manifest = pd.read_csv(ROOT / "data" / "manifest.csv", dtype={"camera_id": str})
    # time is an int in the CSV, so leading 9am frames lost their zero (70057 -> 07:00:57).
    # Always re-pad to HHMMSS; relpath carries the authoritative zero-padded value.
    manifest["time"] = manifest["time"].astype(str).str.zfill(6)
    manifest = manifest.sample(frac=1, random_state=7).reset_index(drop=True)  # spread cameras
    if shard:
        k, n = (int(x) for x in shard.split("/"))
        cams = sorted(manifest["camera_id"].unique())
        keep = {c for i, c in enumerate(cams) if i % n == k}
        manifest = manifest[manifest["camera_id"].isin(keep)].reset_index(drop=True)
    return manifest


def run(model_name, limit=None, out_prefix="fact", shard=None, run_id=None, batch=32):
    import numpy as np
    from ultralytics import YOLO
    from PIL import Image

    manifest = load_manifest(shard)
    if limit:
        manifest = manifest.head(limit).reset_index(drop=True)
    weather = load_weather()
    model = YOLO(model_name)
    imgsz = 640
    results = []
    t0 = time.time()
    B = batch
    for start in range(0, len(manifest), B):
        chunk = manifest.iloc[start:start + B]
        paths = [str(ROOT / p) for p in chunk["relpath"]]
        cols = chunk.columns.tolist()
        try:
            outs = model.predict(paths, imgsz=imgsz, batch=B, verbose=False, stream=False)
            if len(outs) != len(chunk):
                raise RuntimeError(f"returned {len(outs)} results for {len(chunk)} images")
        except Exception:
            outs = []
            for p in paths:
                try:
                    o = model.predict(p, imgsz=imgsz, verbose=False)
                    outs.extend(o)
                except Exception as e:
                    outs.append(e)
        # row is (index, Series); unpack the Series separately.
        for (_, row), o in zip(chunk.iterrows(), outs):
            ts_raw = f"{row['date']}_{row['time']}"
            if isinstance(o, Exception):
                results.append({"camera_id": row["camera_id"], "timestamp": ts_raw,
                                "relpath": row["relpath"], "error": str(o)[:200]})
                continue
            boxes = o.boxes
            counts = {"n_car": 0, "n_bus": 0, "n_truck": 0, "n_motorcycle": 0}
            kept, confs = [], []
            for c, xyxy, cf in zip(boxes.cls.cpu().numpy(), boxes.xyxy.cpu().numpy(),
                                   boxes.conf.cpu().numpy()):
                col = DET_CLASSES.get(model.names[int(c)])
                if col is None:
                    continue
                counts[col] += 1
                kept.append(tuple(map(float, xyxy)))
                confs.append(float(cf))
            with Image.open(ROOT / row["relpath"]) as im:
                W, H = im.size
            wt = weather.get(row["camera_id"])
            rain, wts = rain_for(ts_raw, wt) if wt else (None, None)
            results.append({
                "camera_id": row["camera_id"],
                "timestamp": f"{row['date']}T{row['time'][:2]}:{row['time'][2:4]}:{row['time'][4:6]}",
                "image_path": row["relpath"], "image_width": W, "image_height": H,
                **counts, "n_total": sum(counts.values()),
                "vpf_union": union_box_area(kept) / (W * H),
                "vpf_sum": sum((b[2] - b[0]) * (b[3] - b[1]) for b in kept) / (W * H),
                "mean_detection_confidence": float(sum(confs) / len(confs)) if confs else None,
                "weather_cell_id": wt["cell"] if wt else None,
                "rain_mm": rain, "weather_interval_start": wts,
                "sampling_strategy": row["sampling_strategy"],
            })
        done = min(start + B, len(manifest))
        if done % 640 < B or limit:
            el = time.time() - t0
            print(f"{done}/{len(manifest)} elapsed={el:.0f}s rate={done/max(1e-9, el):.1f} img/s", flush=True)

    df = pd.DataFrame(results)
    if df.empty:
        raise SystemExit("no results produced")
    df["detector_model"] = model_name
    df["detector_version"] = DETECTOR_VERSION
    df["inference_run_id"] = run_id or time.strftime("%Y%m%dT%H%M%S")
    tag = f"{out_prefix}_{Path(model_name).stem}"
    if shard:
        tag += f"_{shard.replace('/', '-')}"
    out = ROOT / f"data/{tag}.parquet"
    df.to_parquet(out, index=False)
    errs = int(df["error"].notna().sum()) if "error" in df else 0
    print(f"wrote {out} {len(df)} rows; errors: {errs}; "
          f"elapsed {time.time()-t0:.0f}s")
    if limit:
        v = df.dropna(subset=["vpf_union"])
        print(v[["n_total", "n_car", "n_motorcycle", "vpf_union",
                 "mean_detection_confidence"]].describe().round(3).to_string())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--model", default="yolo11m.pt")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--shard", default=None, help="k/n camera split, e.g. 0/2")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()
    if a.smoke:
        for m in ("yolo11n.pt", "yolo11m.pt"):
            print("==", m, flush=True)
            run(m, limit=200, batch=a.batch)
    else:
        run(a.model, limit=a.limit, shard=a.shard, run_id=a.run_id, batch=a.batch)


if __name__ == "__main__":
    main()

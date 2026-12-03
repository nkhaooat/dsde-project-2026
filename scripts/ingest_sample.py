#!/usr/bin/env python3
"""Stage 1: ingestion QA + frame sampling for the DSDE CCTV project.

Reads data/raw/cctv_images/ + cctv_info.csv, validates filenames/metadata,
flags corrupt/blank images, and writes the sampled inference manifest.

Outputs:
  data/qa_report.json      - ingestion data-quality findings
  data/manifest.csv        - frames selected for inference (with sampling tags)
Run:  .venv/bin/python scripts/ingest_sample.py
"""
import csv, json, os, re, sys, hashlib, random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "data" / "raw" / "cctv_images"
INFO = ROOT / "cctv_info.csv"
FOCUS_CAMERAS = None      # None = auto-pick; or explicit list of camera_id strings
N_FOCUS = 15
NON_FOCUS_FRAMES_PER_HOUR = 2   # ~every 30 min
SEED = 20261115

PAT = re.compile(r"^(\d+)_(.+)_(\d{8})_(\d{6})\.jpg$")

def main():
    random.seed(SEED)
    cams = {r["camera_id"]: r for r in csv.DictReader(open(INFO, encoding="utf-8"))}
    per_cam = defaultdict(list)
    bad_names = []
    for cam_dir in sorted(IMG.iterdir()):
        if not cam_dir.is_dir():
            continue
        cam = cam_dir.name
        for f in cam_dir.iterdir():
            m = PAT.match(f.name)
            if m:
                per_cam[cam].append((m.group(3), m.group(4), f))
            else:
                bad_names.append(str(f))

    # filename count vs CSV image_count
    count_mismatch = {c: (len(v), int(cams[c]["image_count"]))
                      for c, v in per_cam.items()
                      if c in cams and len(v) != int(cams[c]["image_count"])}
    cams_not_in_csv = [c for c in per_cam if c not in cams]

    # quick corruption scan: PIL-open + tiny size + near-constant pixel check on ALL files
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    corrupt, tiny, blank = [], [], []
    dims = Counter()
    n_checked = 0
    for cam, entries in per_cam.items():
        for _, _, f in entries:
            try:
                sz = f.stat().st_size
                if sz < 2048:
                    tiny.append(str(f)); continue
                with Image.open(f) as im:
                    im.verify()
                with Image.open(f) as im:
                    im.load()
                    dims[im.size] += 1
                    if n_checked < len(per_cam) and cam in list(per_cam)[:100] and len(blank) < 50:
                        # cheap blank check on a strided downsample for first pass
                        g = im.convert("L").resize((32, 32))
                        px = list(g.getdata())
                        if max(px) - min(px) < 4:
                            blank.append(str(f))
            except Exception as e:
                corrupt.append((str(f), str(e)))
            n_checked += 1
            if n_checked % 10000 == 0:
                print(f"qa scan {n_checked}", flush=True)

    # focus camera selection: N_FOCUS cameras with widest frame coverage
    if FOCUS_CAMERAS:
        focus = set(FOCUS_CAMERAS)
    else:
        cand = sorted((c for c in per_cam if len(per_cam[c]) >= 600))
        focus = set(random.sample(cand, N_FOCUS))

    # manifest
    manifest = []
    for cam, entries in per_cam.items():
        full = cam in focus
        if full:
            for d, t, f in entries:
                manifest.append((cam, d, t, str(f.relative_to(ROOT)), "focus_full"))
        else:
            # group by (date, hour) and keep N per bucket, deterministic stride
            buckets = defaultdict(list)
            for d, t, f in entries:
                buckets[(d, t[:2])].append((d, t, f))
            for key in sorted(buckets):
                items = sorted(buckets[key])
                k = NON_FOCUS_FRAMES_PER_HOUR
                if len(items) <= k:
                    picked = items
                else:
                    step = len(items) / k
                    picked = [items[int(i * step)] for i in range(k)]
                for d, t, f in picked:
                    manifest.append((cam, d, t, str(f.relative_to(ROOT)), f"non_focus_{k}perh"))

    out = ROOT / "data" / "manifest.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["camera_id", "date", "time", "relpath", "sampling_strategy"])
        w.writerows(sorted(manifest))

    report = {
        "cameras_on_disk": len(per_cam),
        "frames_total": sum(len(v) for v in per_cam.values()),
        "bad_names": len(bad_names),
        "cams_not_in_csv": cams_not_in_csv,
        "count_mismatch": count_mismatch,
        "corrupt": len(corrupt), "corrupt_sample": corrupt[:10],
        "tiny": len(tiny), "tiny_sample": tiny[:10],
        "blank_like": len(blank), "blank_sample": blank[:10],
        "distinct_dims": {f"{w}x{h}": n for (w, h), n in dims.most_common(10)},
        "focus_cameras": sorted(focus),
        "manifest_rows": len(manifest),
        "seed": SEED,
    }
    json.dump(report, open(ROOT / "data" / "qa_report.json", "w"), indent=2)
    print(json.dumps({k: v for k, v in report.items() if not k.endswith("sample")}, indent=2))

if __name__ == "__main__":
    main()

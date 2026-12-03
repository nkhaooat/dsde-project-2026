#!/usr/bin/env python3
"""Map each CCTV camera to its Open-Meteo best_match grid cell and fetch hourly
rain for 2026-08-25..31 (Asia/Bangkok). Run: python3 fetch_camera_weather.py
Requires: cctv_info.csv next to it. Outputs: camera_weather.parquet-free simple JSON."""
import urllib.request, json, csv, collections, time, sys

ROWS = list(csv.DictReader(open('cctv_info.csv')))
out = {}
cellmap = collections.Counter()
for i, r in enumerate(ROWS):
    u = (f"https://archive-api.open-meteo.com/v1/archive?latitude={r['latitude']}&longitude={r['longitude']}"
         "&start_date=2026-08-25&end_date=2026-08-31&hourly=precipitation,temperature_2m,relative_humidity_2m,"
         "cloud_cover,wind_speed_10m&timezone=Asia%2FBangkok&models=best_match")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(u, timeout=30) as resp:
                d = json.load(resp)
            break
        except Exception as e:
            if attempt == 2: raise
            time.sleep(2)
    cell = (round(d['latitude'], 3), round(d['longitude'], 3))
    cellmap[cell] += 1
    out[r['camera_id']] = {'cell': cell, 'hourly': d['hourly']}
    time.sleep(0.3)
    if i % 20 == 0: print(f"{i}/{len(ROWS)}", flush=True)
json.dump(out, open('camera_weather.json', 'w'))
print("cells:", len(cellmap), "sizes:", sorted(cellmap.values(), reverse=True))

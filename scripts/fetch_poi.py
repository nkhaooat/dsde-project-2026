#!/usr/bin/env python3
"""Chunked Overpass POI fetch around the camera bbox — resumable.

One query per layer (the monolithic union timed out on public mirrors).
Retries across mirrors with 30s backoff. Output: external/osm/poi_<layer>.json
Run to completion: .venv/bin/python scripts/fetch_poi.py
"""
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "external" / "osm"
BBOX = "13.693,100.390,13.829,100.635"
MIRRORS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
LAYERS = {
    "poi_school": 'node["amenity"~"^(school|college|university)$"](%s);way["amenity"~"^(school|college|university)$"](%s);',
    "poi_hospital": 'node["amenity"~"^(hospital|clinic)$"](%s);way["amenity"~"^(hospital|clinic)$"](%s);',
    "poi_transit": 'node["railway"~"^(station|tram_stop)$"](%s);way["railway"~"^(station|tram_stop)$"](%s);',
    "poi_market": 'node["amenity"~"^(marketplace|bus_station)$"](%s);',
    "poi_shop": 'node["shop"~"^(convenience|supermarket)$"](%s);',
    "poi_traffic": 'node["highway"="traffic_signals"](%s);',
}


def fetch(layer: str, q: str) -> bool:
    fp = OUT / f"{layer}.json"
    if fp.exists() and fp.stat().st_size > 5000:
        print(f"{layer}: present, skip")
        return True
    body = f"[out:json][timeout:240];(\n{q}\n);\nout center;"
    for attempt in range(3):
        for mirror in MIRRORS:
            r = subprocess.run(
                ["curl", "-s", "--max-time", "250", "-A", "DSDE-student-research/1.0",
                 "-X", "POST", "--data-binary", body, mirror, "-o", str(fp)],
                check=False,
            )
            ok = r.returncode == 0 and fp.exists() and fp.stat().st_size > 5000 and b"error" not in fp.read_bytes()[:2000]
            if ok:
                print(f"{layer}: OK from {mirror} ({fp.stat().st_size} bytes)")
                return True
            time.sleep(30)
    print(f"{layer}: FAILED after retries")
    return False


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for layer, tmpl in LAYERS.items():
        fetch(layer, tmpl % (BBOX, BBOX) if "%s" in tmpl and tmpl.count("%s") == 2 else tmpl % BBOX)
        time.sleep(15)


if __name__ == "__main__":
    main()

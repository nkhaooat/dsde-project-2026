#!/usr/bin/env python3
"""POPNIX Flood API backfill (flood.pop.in.th) — measured rain gauges,
road-flood depths, canal levels. Read-only GETs, no key, limit 300/min/IP
(so we sleep 0.3s between calls anyway).

COVERAGE FINDING (verified 2026-11-23): server-side archive starts
2026-09-29 15:00 Thai time. The CCTV week (2026-08-25..31) returns empty.
So: pull hourly snapshots from 2026-09-29 15:00 to now for the
current-year flood story; August evidence comes from the BMA episode
dataset instead (external/bangkok-street-flooding-episodes-2021-2026.csv).

Resumable: one JSON file per (kind, timestamp); existing files are skipped.
Output: external/popnix/{rain,roads,canals}/rain@<ts>.json etc.
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

BASE = "https://flood.pop.in.th"
ENDPOINTS = {
    "rain": "/api_rain.php",
    "roads": "/api_roads.php",
    "canals": "/api_overview.php",
}
ARCHIVE_START = datetime(2026, 9, 29, 15, 0)  # Thai time, server-side earliest
OUT = Path(__file__).resolve().parent.parent / "external" / "popnix"
STEP = timedelta(hours=1)
SLEEP = 0.3


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "DSDE-student-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    kind = sys.argv[1] if len(sys.argv) > 1 else "rain"
    start = datetime.strptime(sys.argv[2], "%Y-%m-%dT%H:%M") if len(sys.argv) > 2 else ARCHIVE_START
    stop = datetime.strptime(sys.argv[3], "%Y-%m-%dT%H:%M") if len(sys.argv) > 3 else datetime.now().replace(minute=0, second=0, microsecond=0)
    assert kind in ENDPOINTS, f"kind must be one of {list(ENDPOINTS)}"
    outdir = OUT / kind
    outdir.mkdir(parents=True, exist_ok=True)
    t = start
    done = skipped = fail = 0
    while t <= stop:
        at = t.strftime("%Y-%m-%dT%H:%M")
        fp = outdir / f"{kind}@{at}.json"
        if fp.exists():
            skipped += 1
        else:
            url = f"{BASE}{ENDPOINTS[kind]}?at={at}"
            try:
                data = fetch(url)
                fp.write_text(json.dumps(data, ensure_ascii=False))
                n = len(data.get("stations", data.get("roads", [])))
                print(f"{at}: {n} records", flush=True)
                done += 1
            except Exception as e:  # noqa: BLE001 — resumable, keep going
                fail += 1
                print(f"{at}: FAIL {e}", flush=True)
            time.sleep(SLEEP)
        t += STEP
    print(f"[{kind}] done={done} skipped={skipped} fail={fail} -> {outdir}")


if __name__ == "__main__":
    main()

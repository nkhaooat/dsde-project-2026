#!/usr/bin/env python3
"""NASA POWER (MERRA-2) daily rainfall at every camera point, observation week.

Independent gridded-rainfall source #2 vs the Open-Meteo cells already in the
fact table -> feeds the 'how much does rain measurement choice change the
answer' methodology chapter.
API: https://power.larc.nasa.gov (no key, community=RE, PRECTOTCORR mm/day).
Output: external/power_camera_rain.csv (resumable: skips existing rows).
"""
from pathlib import Path

import pandas as pd
import urllib.request
import time

ROOT = Path(__file__).resolve().parent.parent
FP = ROOT / "external/power_camera_rain.csv"
START, END = "20260824", "20260831"  # +1 day before for lag features


def fetch_point(lat: float, lon: float) -> dict:
    url = (
        "https://power.larc.nasa.gov/api/temporal/daily/point"
        f"?parameters=PRECTOTCORR&start={START}&end={END}"
        f"&latitude={lat:.4f}&longitude={lon:.4f}&community=RE&format=JSON"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "DSDE-student-research/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json_loads(r.read())
    return d["properties"]["parameter"]["PRECTOTCORR"]


def json_loads(b):
    import json

    return json.loads(b)


def main() -> None:
    info = pd.read_csv(ROOT / "cctv_info.csv")
    done = set()
    if FP.exists():
        done = set(pd.read_csv(FP).camera_id.astype(str))
    rows = []
    for _, c in info.iterrows():
        cid = str(c.camera_id)
        if cid in done:
            continue
        try:
            series = fetch_point(c.latitude, c.longitude)
        except Exception as e:  # noqa: BLE001
            print(f"{cid}: FAIL {e}", flush=True)
            continue
        for day, mm in series.items():
            rows.append({"camera_id": cid, "date": day, "power_precip_mm": mm})
        print(f"{cid}: ok", flush=True)
        time.sleep(0.5)
        if len(rows) >= 400:  # checkpoint every ~50 cameras
            pd.DataFrame(rows).to_csv(FP, mode="a", header=not FP.exists(), index=False)
            done.update({r["camera_id"] for r in rows})
            rows = []
    if rows:
        pd.DataFrame(rows).to_csv(FP, mode="a", header=not FP.exists(), index=False)
    df = pd.read_csv(FP)
    print(f"rows={len(df)} cameras={df.camera_id.nunique()}/100 -> {FP}")


if __name__ == "__main__":
    main()

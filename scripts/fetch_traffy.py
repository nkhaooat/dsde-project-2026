#!/usr/bin/env python3
"""Traffy Fondue public API fetch for the CCTV week + September flood peak.

Endpoint: https://publicapi.traffy.in.th/share/teamchadchart/search
Found via icyice1998/Flood (fetch_data.py). NOTE: the problem_type query
param is IGNORED (verified 2026-11-23: unfiltered results returned) and
problem_type_abdul is empty — so flood filtering is client-side on Thai text.
Timestamp semantics: results ordered by activity; rows carry both `timestamp`
and `last_activity` — keep both, decide downstream.

Output: external/traffy_flood_<start>_<end>.jsonl (flood-matching tickets only,
deduped by ticket_id) + full-window counts to stdout.
"""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "external"
URL = "https://publicapi.traffy.in.th/share/teamchadchart/search"
PAGE = 500
MAX_PAGES = 30
# flood-ish signals in Thai citizen reports
FLOOD_RX = re.compile(
    r"ท่วม|น้ำขัง|น้ำรอ|ระบายน้ำไม่ทัน|ท่อ.*น้ำ|น้ำลด|ท่อน้ำ|น้ำเอ่อ"
)

WINDOWS = [
    # one day per request: the API 500s on wide windows / deep offsets
    ("2026-08-25", "2026-08-26"),
    ("2026-08-26", "2026-08-27"),
    ("2026-08-27", "2026-08-28"),
    ("2026-08-28", "2026-08-29"),
    ("2026-08-29", "2026-08-30"),
    ("2026-08-30", "2026-08-31"),
    ("2026-08-31", "2026-09-01"),
    ("2026-09-24", "2026-09-25"),
    ("2026-09-25", "2026-09-26"),
    ("2026-09-26", "2026-09-27"),
]


def get(url: str, retries: int = 3) -> dict:
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "DSDE-student-research/1.0"}
            )
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 — API is flaky at deep offsets
            last = e
            time.sleep(3 * (attempt + 1))
    raise last


def fetch_window(start: str, end: str) -> None:
    fp = OUT / f"traffy_flood_{start}_{end}.jsonl"
    if fp.exists():
        print(f"{start}: present, skip")
        return
    rows, seen = [], set()
    total = None
    for page_i in range(MAX_PAGES):
        qs = urllib.parse.urlencode(
            {"limit": PAGE, "offset": page_i * PAGE, "start": start, "end": end}
        )
        d = get(f"{URL}?{qs}")
        res = d.get("results") or []
        total = d.get("total")
        for r in res:
            tid = r.get("ticket_id")
            if tid in seen:
                continue
            seen.add(tid)
            text = (r.get("description") or "") + " " + (r.get("address") or "")
            if FLOOD_RX.search(text):
                rows.append(r)
        print(f"{start}: page {page_i} -> {len(res)} (total={total}, flood so far={len(rows)})", flush=True)
        if len(res) < PAGE or len(seen) >= (total or 0):
            break
        time.sleep(1.5)
    with fp.open("w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{start}..{end}: window_total={total} flood_matched={len(rows)} -> {fp.name}")


def main() -> None:
    for start, end in WINDOWS:
        fetch_window(start, end)


if __name__ == "__main__":
    main()

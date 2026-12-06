# Slide deck review — Canva `DAHcwlTFJi4`, 15 slides

Reviewed 2026-12-06 by reading all 15 slides in Canva present mode. Each finding below
is tied to a slide and to a check I actually ran against the repo. Nothing here is a
subjective taste comment unless it says so.

Verdict: the deck is well built and the structure maps almost 1:1 onto the rubric. It
has **three blocking defects** (a duplicated slide, a misdefined metric, and no links on
the closing slide) plus a handful of number-vs-caption mismatches. Fix the three
blockers and it is submission-ready.

---

## Blocking

### B1 · Slide 6 duplicates slide 5

Slides 5 and 6 are both "Data Engineering · INGEST, PROCESS & STORE" with identical
text. They are not byte-identical (different MD5) but the visible content is the same,
so the audience sees the same slide twice while the counter advances.

**Cost:** 1 of 15 slides wasted, and it reads as a build error to a grader.

**Fix:** replace slide 6 with the one thing the rubric explicitly asks for and the deck
is currently missing — the interconnection diagram. `docs/diagrams/overview_16x9.png`
is now in the repo, 16:9, 3200×1800, with all four numbered components and clean
margins. Put it on slide 6 full-bleed and delete the duplicate.

### B2 · Slide 7 defines occupancy incorrectly

Slide 7 says: `Occupancy & congestion score — พื้นที่กล่องรถต่อพื้นที่ภาพ`
("vehicle box area over image area").

That is `vpf_union`, and it is right for the *input* to the score. But the metric the
deck actually reports everywhere else is `congestion_score`, which is
`(vpf_union − median_cam) / IQR_cam` — per-camera median/IQR normalised, per
`docs/PLAN.md` line 26 and `scripts/enrich_fact.py`.

As written, a viewer concludes that 0.113 (slide 9) is a fraction of image area. It is
not; it is a z-score-like quantity on that camera's own distribution.

**Fix:** one line — `Occupancy = vehicle box area / image area; congestion score
normalises it to each camera's own median and IQR.`

This matters more than it looks: it is the slide that makes the later cross-camera
claims defensible, and right now it removes the defensibility.

### B3 · Slide 15 has no links

The closing slide has no URL, no QR code, and no repo link. The rubric scores the
submission package on the YouTube and Drive links being reachable, and the deck is the
artifact a grader opens first.

**Fix:** add repo URL, YouTube URL, and Drive folder URL to slide 15.

---

## Number and caption mismatches

### N1 · Slide 9 "83/100" does not reproduce — I get 82

Slide 9 claims 83/100 cameras have lower weekend than weekday occupancy. Recomputed
from `data/fact_yolo11m.parquet` on `vpf_union`, mean per camera per daytype:

| Definition | Result |
|---|---|
| mean vpf_union, weekend < weekday | **82 / 100** |
| median vpf_union | 87 / 100 |
| mean n_total | 93 / 100 |
| median n_total | 79 / 100 |

None gives 83. The 0.78 ratio on the same slide *does* reproduce exactly (0.778), as do
the chart values 17:00 = 0.113 and 06:00 = 0.057 (per-camera hourly mean, then mean
across cameras). So the slide mixes a correct computation with one number from a
definition I cannot reconstruct.

**Fix:** change to **82/100**, or re-derive 83 from whatever script produced it and
record the definition. Do not ship a number that cannot be reproduced from the repo —
that is exactly the failure mode the project is otherwise careful about.

### N2 · Slide 8 silhouette labels are swapped relative to the text

Slide 8 says `Silhouette 0.54 (3 ช่วงเวลา), 0.26 (รายชั่วโมง)` — 0.54 for "3 time
periods", 0.26 for "hourly". The repo's `data/clustering_report.txt` has:

- `profile(smoothed): silhouette k3 = 0.259` — the hourly/smoothed profile space
- `feature-blocks: silhouette k3 = 0.541` — the three-block (am/mid/pm) feature space

So the two numbers are right, but "(3 ช่วงเวลา)" reads as "3 time periods" when it
actually means the **three relative-occupancy feature blocks**, not three time periods.
A careful reader will hear "3 periods vs hourly" and think these are two time
resolutions of the same thing.

**Fix:** `Silhouette 0.54 (am/mid/pm feature blocks), 0.26 (hourly profile shape)`.

### N3 · Slide 8 omits the strongest validation number and the honest caveat

Slide 8 says only "ขอบเขตกลุ่มไม่คมชัด" (boundaries not sharp) plus the two
silhouettes. The deck never shows **seed stability ARI 1.000 across 20 seeds** — the
single most convincing robustness number in the project — and never shows the
**cross-representation ARI 0.236**, which is the honest caveat that belongs next to it.

Both already appear on dashboard page 2 (slide 12 shows them in the screenshot), so the
decks and dashboard are inconsistent about the same finding.

**Fix:** add `seed ARI 1.000 (20 seeds)` and `cross-representation ARI 0.24` to slide 8.

### N4 · Slide 12 table says 0.83, the dashboard says 0.82

The slide 12 screenshot's table reads All-day busy **0.82**; my recomputation gives
0.829 → 0.83. The current app code (`app/main.py:199-203`) computes
`vpf_union.mean()` per camera then `round(2)` within cluster, which yields 0.83.

So the screenshot is from an older code state. This is the same staleness as B-series
`width="stretch"` fix below.

**Fix:** re-shoot the dashboard screenshots (see S1).

---

## Stale screenshots

### S1 · Every dashboard screenshot predates the current app code

Slide 11 and slide 12 screenshots show a yellow banner:

> The keyword arguments have been deprecated and will be removed in a future release.
> Use `config` instead to specify Plotly configuration options.

Current `app/main.py` uses `width="stretch"` throughout and produces **zero warnings**
on all three pages (verified by running AppTest against the live app). So the
screenshots were captured before that fix and a grader — or the video — will show a
deprecation banner over the product demo.

Also visible in slide 12: the sidebar caption reads "(DTW removed)" where the code says
"(FOV removed)". `app/main.py:45-47` says "shape-normalized profiles (FOV removed)".

**Fix:** re-shoot pages 1–3 with `tests/shoot_dashboard.py` against the current app and
replace the screenshots. This is cheap and removes a visible defect from two slides.

### S2 · Slide 3 image-resolution claim is right but worth checking the source

Slide 3 says "ส่วนใหญ่ 352×288 px" (mostly 352×288). Verified: 26,609 of 26,832 frames
are 352×288, with 211 at 348×261 and 12 at 246×205. Claim is correct.

---

## Structure vs the rubric

Mapping the 15 slides to what the instructor deck asks for:

| Rubric requirement | Slide | Status |
|---|---|---|
| 1. Explanation of data used, incl. additional sources | 3 | met (sources named; counts not shown) |
| 2a. Breakdown of each required component | 2, 5, 7, 11 | met |
| 2b. **A diagram showing how they interconnect** | — | **missing** (B1 fix supplies it) |
| 2c. Analysis results | 8, 9, 10, 13 | met |
| 3. Demo of interesting results | 11–12 | screenshots only, no live demo |
| Source code | 15 | **no link** (B3) |
| Slides PDF | — | export still pending |
| Drive folder, viewer access | 15 | **no link** (B3) |

Two structural gaps beyond the blockers:

**Component 4 (Insights) gets no dedicated slide.** It is folded into slides 8–9 and the
conclusion table. Component 1 gets two slides (5, 6), component 2 gets two (7, 8), the
dashboard gets three (11, 12, 13) — component 4 gets none. Since the rubric lists it as
one of four required components, give it one slide: three findings, one line each.

**The scraping task is under-sold.** Slide 5 mentions seven sources in a footer banner
and slide 3 mentions a few logos, but there is no slide that says "we scraped 7 sources,
2 of them needed a headless browser, and here is what each one bought us". That is a
scored sub-item with an explicit threshold (3 simple / 1 advanced). It deserves a slide
of its own rather than a banner.

**Speaking-time check:** 15 slides for 15 minutes is the right density — roughly 60s
per slide — but only if slide 6 is a diagram (which the presenter narrates once) rather
than a duplicate. With the duplicate removed, the deck is 14 content slides plus a
diagram, which fits comfortably.

---

## What is verified correct

Worth stating so nothing gets "fixed" that is already right:

- 100 cameras, 61,319 images, 25–31 Aug 2026 — all match `data/qa_report.json`.
- 26,832 processed frames, 0 corrupted — match QA report and fact table row count.
- 16 / 37 / 47 camera profiles and their peak hours (08:00 / all-day / 17:00) — match
  `data/camera_clusters.csv` and `app/_data.py` names.
- Peak hour 17:00 — correct by three independent computations.
- Weekend ratio 0.78 — reproduces exactly (0.778).
- Car P 1.00 / R 0.87, truck P 0.24, motorcycle R 0.34 — match
  `data/detector_eval_summary.json`.
- Night zero-detection 9.3% → 24.1% (civil twilight) — match
  `data/followup_lowlight_summary.json`.
- Rain cell median 3.34 km — matches `data/followup_cell_distance_summary.json`.
- Longdo r = 0.65 / 0.71 / 0.24 with n = 112 — matches `data/dash_external_stats.json`.
- Bronze/Silver/Gold layering — accurate description of `data/`.
- The three dashboard page names — match `app/main.py`.
- Slide 13's "inconclusive, not an effect estimate" framing — this is the right call and
  the β-flip footnote is accurate to `data/rain_diagnostics_v2_output.txt`.

---

## Fix list, in priority order

1. Replace slide 6 with `overview_16x9.png`; delete the duplicate. *(B1)*
2. Correct the occupancy/congestion definition on slide 7. *(B2)*
3. Add repo + YouTube + Drive links to slide 15. *(B3)*
4. Change 83/100 → 82/100 on slide 9. *(N1)*
5. Fix the silhouette labels on slide 8; add seed ARI 1.000 and cross-rep ARI 0.24. *(N2, N3)*
6. Re-shoot the three dashboard screenshots. *(S1, N4)*
7. Add one Insights slide and one scraping slide (deck goes 15 → 16 or 17 slides;
   still fine for 15 minutes if the demo is scripted tightly).

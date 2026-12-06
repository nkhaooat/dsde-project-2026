# Presentation plan — 15-minute YouTube video + slide deck

Deadline: **Sun 6 Dec 2026**. Repo state when this was written: `94e0056` (PR #1 and #2 merged).

This document is the shooting script. Every number in it was re-computed from the
committed artefacts on 2026-12-06, not copied from earlier reports.

**The deck already exists** — Canva `DAHcwlTFJi4`, 15 slides, reviewed slide-by-slide in
`docs/REVIEW_slides.md`. That review found three blocking defects (a duplicated slide,
a misdefined occupancy metric, and no links on the closing slide). Section 7 below is
ordered against the deck as it stands, not against a deck built from scratch.

---

## 1. What the instructor actually requires

From `2110403_2026s1_Project_CEDT`, Part 2 (Submission Package, 5%):

| Requirement | Our status |
|---|---|
| Video on YouTube, unlisted or public, 15 min, shared in Discord `#project-showroom` by deadline | **NOT DONE** |
| Video must contain (1) explanation of data used, incl. additional sources | script below |
| (2) breakdown of each required component **+ a diagram showing how they interconnect** + analysis results | `docs/diagrams/overview.png` exists — use it |
| (3) demo of interesting analysis results | dashboard is ready |
| Source code | public repo, ready |
| Presentation slides as **PDF** | **NOT DONE** |
| Google Drive folder, "anyone with the link = viewer", linked on myCourseVille | **NOT DONE** |

Two hard-fail conditions stated in the deck: if either the YouTube link or the Drive
link cannot be opened, the work scores **0**. Verify both links in an incognito window
before submitting.

Submission is a single MCV submission by the group. Discord post needs a short
project description alongside the video.

### Component coverage map (Part 1, 10%)

The deck asks for four components, and explicitly says web scraping does **not** count
toward Data Engineering.

1. Data Engineering — `scripts/ingest_sample.py` (QA + sampling), `scripts/infer.py`, `scripts/enrich_fact.py`
2. Data Science — `scripts/cluster_cameras.py`, `scripts/rain_diagnostics_v2.py`, `scripts/followups_eval.py`, `scripts/score_detector_eval.py`
3. BI Dashboard — `app/main.py`, 3 pages, Streamlit + Plotly
4. Insights — three archetypes, weekend ratio, detector limits, rain inconclusive

Separate scraping task — 7 external sources, described in §4.

One grading risk to flag: the deck says "workflow management can be considered part
of data engineering, so it would be great if the entire process run end-to-end."
We have no orchestrator (no Makefile, no DVC, no Airflow). The README lists the steps
in order but nothing executes them as one command. **Claim "documented, manually
sequenced pipeline", never "end-to-end orchestrated".** A 20-line `Makefile` would
close this if there is time after the deliverables exist.

---

## 2. Verified project state (numbers to say on camera)

| Item | Value | Source |
|---|---|---|
| Cameras | 100 | `data/qa_report.json` |
| Images on disk | 61,319 | `data/qa_report.json` |
| Corrupt / bad names / blank | 0 / 0 / 0 | `data/qa_report.json` |
| Dead-feed frames excluded | 504 (0.8%) | `data/qa_report.json` |
| Sampled frames (fact table) | 26,832 | `data/fact_yolo11m.parquet` |
| Sampling split | 15 focus cams full cadence (9,116) + 85 cams 2/hour (17,716) | `data/manifest.csv` |
| Window | 25–31 Aug 2026, 7 days, one of each weekday | fact table |
| Archetypes | Morning-peaked 16 / All-day busy 37 / Evening-peaked 47 | `data/camera_clusters.csv` |
| Silhouette (k=3, feature blocks) | 0.541 | `data/clustering_report.txt` |
| Seed stability (ARI, 20 seeds) | 1.000 | `data/clustering_report.txt` |
| Cross-representation ARI | 0.236 (reported as a sensitivity note) | `data/clustering_report.txt` |
| Network peak hour | 17:00 (mean vpf 0.113 at 17:00 vs 0.057 at 06:00, per-camera then averaged) | recomputed |
| Weekend / weekday occupancy | 0.78x overall (0.71 / 0.83 / 0.77 by archetype) | recomputed, per-camera vpf median ratio |
| Cameras with lower weekend occupancy | **82/100** on mean vpf (the deck's "83" does not reproduce — see REVIEW_slides N1) | recomputed |
| Rain model B (primary) | β = −0.00037, t = −0.49, n = 10,305 camera-hours | `data/rain_diagnostics_v2_output.txt` |
| Rain cell distance | median 3.34 km, max 5.47 km, 79/100 cams > 2 km | `data/followup_cell_distance_summary.json` |
| Detector car | P 1.00 / R 0.87 | `data/detector_eval_summary.json` |
| Detector truck | P **0.24** / R 0.93 | same |
| Detector motorcycle | P 1.00 / R **0.34** | same |
| Zero-detection rate | 9.3% day → 24.1% night (civil twilight, not clock) | `data/followup_lowlight_summary.json` |
| Longdo external validation | r = 0.653 (n=112), 0.711 at ≥90 cams, 0.237 after two-way demeaning | `data/dash_external_stats.json` |

Note on wording: the archetype names come from `app/_data.py`; the numeric cluster ids
are ordered differently from the original report, so **quote counts (16/37/47) and not
cluster ids** on camera.

---

## 3. The 15-minute script, mapped onto the existing deck

The timings below are the shooting script. The slide numbers in the left margin are the
**existing Canva slides**, so you can follow along in the deck while recording. Where the
deck does not yet have a slide for a section (the interconnection diagram, the Insights
component, the scraping summary), the section says which slide to add.

Timing is deliberately front-loaded on the required components and back-loaded on the
dashboard demo, because the deck calls presentation quality a key evaluation factor.
Leave 30 seconds of slack per section; talking to slides always runs long.

### 0:00 – 0:50 · Title and one-sentence claim — slide 1

Members, course code — already on it.

Say: "We turned 61,319 public Bangkok traffic-camera images into a structured
traffic dataset, and asked three questions of it: what daily shapes do these roads
have, what happens on a weekend, and does rain change anything."

Do not open with the agenda. Slide 2 is a components overview, which serves as the
agenda after the claim.

### 0:50 – 1:20 · Overview — slide 2

Four components, one line each, 8 seconds each. This is a signpost, not content.

### 1:20 – 3:00 · The data — slide 3

Source: BMA traffic CCTV, 100 locations, 25–31 Aug 2026, 61,319 images, mostly
352×288 px (verified: 26,609 of 26,832 frames are exactly that).

Slide 3 names the external sources by category. Say the cross-check result here, because
it is not on any slide: two independent rainfall sources, Open-Meteo hourly and NASA
POWER daily, agree at Pearson 0.593 / Spearman 0.649 over 700 camera-days — and the
disagreement is **asymmetric**: 100 camera-days where Open-Meteo is wet and POWER is
dry, zero the other way. That asymmetry is the seed of the rainfall honesty story, so
plant it now.

Also say plainly what the data cannot support: occupancy is visible vehicles in one
fixed view, not calibrated volume; seven days is one of each weekday; no incident labels.
Getting this in early buys credibility for the later "inconclusive".

### 3:00 – 5:00 · Component 1, Data Engineering — slides 4, 5

Slide 4 is the pipeline overview. Slide 5 is the ingest/process/store breakdown.

Two facts worth a sentence each, because they are the actual engineering:
- QA over 61,319 files found 0 corrupt but 504 pure-white dead-feed frames (0.8%),
  excluded before sampling rather than modelled as "zero cars".
- Bronze/Silver/Gold is real: raw images → `fact_yolo11m.parquet` → analysis tables.

Mention the storage discipline: raw archive and the 46 MB / 12 MB OSM dumps are not
committed; they regenerate from saved Overpass queries via `scripts/fetch_poi.py`. That
is reproducibility, not a gap — say it that way.

**Skip past the duplicate slide 6** once it is replaced (see §7).

### 5:00 – 6:30 · The interconnection diagram — new slide after 5

This is the one artifact the rubric names explicitly: "a diagram illustrating how they
interconnect". Use `docs/diagrams/overview_16x9.png`, already in the repo at 3200×1800,
16:9, all four components numbered, sources colour-separated from pipeline boxes.

Do not read the boxes aloud. Explain the **arrows**: CCTV and weather both land in Data
Engineering; Data Engineering and Data Science exchange both ways because sampling
decisions depend on detector behaviour; external sources enter at the dashboard layer
because they are context, not model input; everything converges into Insights.

This replaces the duplicate slide 6, so it costs no extra time.

### 6:30 – 8:30 · Component 2, Data Science — slide 7, 8

Slide 7 first, but **fix the occupancy line before recording** (§7 item 2): occupancy is
vehicle box area over image area; the congestion score normalises that to each camera's
own median and IQR. Without that sentence the cross-camera claims look unjustified, and
with it they are.

Slide 8, clustering and validation. Say silhouette 0.541 (feature blocks) and seed ARI
1.000 across 20 seeds, then immediately the honest part: clustering on raw profile
*shape* reproduces the same three archetypes but assigns cameras differently
(ARI 0.236). "We report that as a sensitivity, we did not hide it" is the single
strongest signal of analytical maturity in the project.

### 8:30 – 9:30 · Component 4, Insights — new slide

The deck currently has no slide for component 4, which is one of the four scored
components. Three findings, one line each:

- Roads have three stable daily shapes; the evening-peaked class is the largest (47/100).
- Network occupancy peaks at 17:00 and the weekend runs at 0.78x weekday in this week.
- Rain is undetermined, and we can say exactly why.

### 9:30 – 10:30 · Rainfall, the negative result — slide 13 (or pull it forward)

β = −0.00037, t = −0.49, n = 10,305 camera-hours, then the two flips:
leave-one-cell-out flips sign when cell 13.743_100.579 is dropped, leave-one-date-out
flips when 29 Aug is dropped. State it as a result, not an apology: the association is
**undetermined**, and the reason is measurement design — the rainfall grid cell is a
median 3.34 km from the camera, so "looks dry" is geography, not resolution.

If slide 13 stays where it is in the deck, deliver this section there instead and keep
the running order of the deck. Either way, do not split the rain story across two points
in the talk.

### 10:30 – 12:30 · Component 3, Dashboard demo — slides 11, 12

`streamlit run app/main.py --server.port 8533`

Demo order, ~40 seconds each:
1. **Traffic Explorer** — pick a date, drag the hour slider to 17:00, show the network
   lighting up; then drop to 21:00. Same camera, same definition.
2. **Pattern Discovery** — the three archetype panels, then the weekend/weekday table
   (0.71 / 0.83 / 0.77). Say "descriptive of this one week" while the number is on screen.
3. **Data Quality & Rainfall** — detector confusion, then the Longdo external
   validation r = 0.65, then the rain-geography panel.

Pre-record this segment. A live demo with a Streamlit cold start is the most likely way
to lose two minutes you do not have. Re-shoot the stills first (§7 item 6) so slides
11–12 show the current app without the Plotly deprecation banner.

### 12:30 – 13:30 · External validation — slide 10

r = 0.65 hourly (n = 112), 0.71 at ≥90 cameras, 0.24 after removing day and hour. The
0.24 is the interesting one: most of the agreement is shared time-of-day structure, not
per-camera signal. Say that rather than leading with 0.65.

### 13:30 – 14:20 · Limitations — slide 14

Already correct on the slide. Read the four boxes quickly and add the one number the
slide omits: truck precision 0.24 because vans, pickups and sam-lors get labelled truck
— and occupancy uses all boxes regardless of class, so congestion is unaffected.

### 14:20 – 15:00 · Conclusion — slide 15

Add repo URL, YouTube URL, Drive URL (§7 item 3). Stop talking before 15:00 — the rubric
says 15 minutes and overrunning reads as poor execution.

---

## 4. The scraping section — how to present it

The rubric wants "at least 3 additional data sources" via simple scraping/APIs, or 1
source if advanced tooling (Playwright/Selenium/Crawlee) was needed. We have seven,
two of which needed a real browser.

| Source | Method | What it gave us |
|---|---|---|
| Open-Meteo archive | plain HTTP API | hourly rainfall per camera, the primary weather join |
| NASA POWER | plain HTTP API | daily rainfall per camera, the independent cross-check |
| OSM Overpass | plain HTTP API | road class, lanes, POIs — camera dimension table |
| BMA open data | CSV/XLSX download | flood-risk points, Aug-2026 intersection volumes |
| BEM MRT ridership | page scrape | citywide rail context |
| Longdo congestion index | **Playwright** (JS-rendered) | 2,016/2,016 readings, the external congestion validation |
| Traffy Fondue | **Playwright** (API 500s on wide windows) | citizen flood complaints, 11,004 unique tickets |

Say the count as "seven sources, two behind a headless browser", which satisfies both
branches of the rule and is simply true. If asked why we went past three: because the
extra sources are what let us *validate* rather than just decorate — Longdo is a
correlation check, POWER is a measurement-error check, BMA volumes are a plausibility
check.

**Gap to fix before recording:** the Longdo fetch and comparison code lives outside the
repo (`~/clawd/dsde-gap-hunt/scripts/fetch_longdo_index.py`,
`compare_longdo_yolo.py`), and the only in-repo writer of the `dash_longdo_*.csv`
files does not exist. A grader reading the source cannot reproduce page 2's validation
block. Either copy those two scripts into `scripts/` (they are small) or state on the
slide that they are archived separately. Copying is cheap and strictly better.

---

## 5. Work split — you and JJ

JJ authored PR #1 (pipeline diagrams, 132 lines of mermaid + rendered PNGs) and PR #2
(requirements), and he owns the Canva deck. The split below gives him the deck-editing
work he is already set up for and keeps the analytical narrative with you.

### You (Oat) — owner of the analytical narrative

1. **Decide the deck fixes** in §7 — the content calls (occupancy definition, 83→82,
   silhouette labels, the new Insights slide). JJ can make the edits; he cannot make
   these judgements.
2. **Narrate 3:00–14:20** in the recording.
3. **Record the dashboard demo** (§3, 10:30–12:30) — it needs the data loaded and the
   right camera picked.
4. Re-shoot the three dashboard screenshots against current code (§7 item 6).
5. Fix the Longdo reproducibility gap in §4 (30 min).
6. Own the submission: Drive folder, PDF export, MCV upload, Discord post.

### JJ — owner of the deck and the packaging

1. **Slide 6 replacement** — drop `docs/diagrams/overview_16x9.png` in and delete the
   duplicate. He made the original diagrams, so he knows the deck's visual language.
2. **The number and label edits** on slides 7, 8, 9 once Oat confirms them (§7 items 2–5).
3. **Add the two missing slides** — Insights and the scraping summary (§7 item 7).
4. **Links on slide 15** — repo, YouTube, Drive.
5. **Export to PDF** and test the Drive link in an incognito window. Report back, do not
   just assume.
6. **Narrate 1:20–3:00 (the data section)** if a second voice is wanted; the source list
   is his to defend.

### What must not be split

Do not split the demo. One person drives the screen, one person talks; swapping mid-demo
wastes the segment. Do not split the closing section either — a two-voice close reads
as unplanned.

### Sequence

1. JJ replaces slide 6 and makes the numeric edits (2, 4, 5) — these are unambiguous.
2. Oat re-shoots screenshots and confirms the occupancy wording (§7 item 2).
3. JJ adds the two missing slides (Insights, scraping) using §3 and §4 as the source.
4. One timed read-through at the desk. Expect 17 minutes on the first pass and cut.
5. Record in order: demo capture first (it is the riskiest), then talking-head segments.
6. Export PDF, upload unlisted, post to Discord, submit.

---

## 6. Completeness verdict against the rubric

| Rubric item | Weight | Status |
|---|---|---|
| Component 1 Data Engineering (incl. cleansing) | part of 10% | **complete** — QA, sampling, inference, enrichment, documented lineage |
| Component 2 Data Science | part of 10% | **complete** — clustering with validation, regression with robustness, detector eval |
| Component 3 BI Dashboard | part of 10% | **complete** — 3 pages, all render clean under AppTest |
| Component 4 Insights | part of 10% | **complete** — three findings, one of them deliberately negative |
| Web scraping, ≥3 sources | part of 10% | **complete** — 7 sources, 2 via Playwright |
| End-to-end automation | "would be great" | **not met** — sequenced pipeline, no orchestrator |
| Presentation video | part of 5% | **not started** |
| Slides (15-slide Canva deck) | part of 5% | **built**, 3 blocking defects + 4 number mismatches — see `REVIEW_slides.md` |
| Slides PDF export | part of 5% | **not started** |
| Drive folder + MCV + Discord | part of 5% | **not started** |

Implementation is done. Everything outstanding is packaging, and packaging is where
the 0-score risk lives — a perfect repo with a private Drive link scores zero.

## 7. Do these before submitting, in this order

Ordered so that the two 0-score risks (dead links) are closed early and the deck defects
are fixed before anyone records.

1. **Replace slide 6** with `docs/diagrams/overview_16x9.png` (3200×1800, already in the
   repo). Delete the duplicate.
2. **Fix the occupancy / congestion-score definition** on slide 7.
3. Change **83/100 → 82/100** on slide 9 (the current number does not reproduce).
4. Fix the **silhouette labels** on slide 8; add seed ARI 1.000 and cross-rep ARI 0.24.
5. **Re-shoot the three dashboard screenshots** — the ones in the deck predate the
   `width="stretch"` fix and show a Plotly deprecation banner.
6. **Add the two missing slides**: Component 4 Insights, and a scraping summary
   (7 sources, 2 behind a headless browser, what each one bought).
7. **Add repo + YouTube + Drive links** to slide 15.
8. Copy the two Longdo scripts into `scripts/` and commit (§4).
9. Export the deck to PDF.
10. Record and edit the video; upload unlisted.
11. Create the Drive folder, set "anyone with the link → viewer", put the repo link,
    slides PDF, and video link inside.
12. Open the Drive link **and** the YouTube link in a private window, logged out.
13. Post to Discord `#project-showroom` with a short description.
14. Submit on MCV.

Full per-slide findings with the evidence behind each number: `docs/REVIEW_slides.md`.

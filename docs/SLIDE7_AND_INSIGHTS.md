# Slide 7 fix (B2) + new Insights slide — exact wording and assets

Two things to change in the Canva deck `DAHcwlTFJi4`. Copy-paste text is in boxes; the
PNG assets are in `docs/slide_assets/` and are built in the deck's own palette
(#185840 green, #F0F0E8 paper, #00C0C8 teal accent, #C4761A orange).

---

## Part 1 — Slide 7, correcting the occupancy definition (B2)

### What is wrong now

The current row reads:

| Category | Model or metric | Thai explanation |
|---|---|---|
| **Metric** | **Occupancy & congestion score** | พื้นที่กล่องรถต่อพื้นที่ภาพ |

"พื้นที่กล่องรถต่อพื้นที่ภาพ" = vehicle box area ÷ image area. That is `vpf_union`, and
it is only the *input*. Every number the deck reports — 0.113 at 17:00, the 0.78 weekend
ratio, the clustering inputs — is `congestion_score`, which is

```
congestion_score = (vpf_union − median_cam) / IQR_cam
```

from `scripts/infer.py:158` (vpf_union = exact union box area ÷ image area) and
`scripts/enrich_fact.py:47-56` (per-camera median and IQR over all of that camera's
sampled frames; `congestion_defined=False` where IQR = 0).

As written, a viewer reads 0.113 as "11% of the image is vehicles". It isn't — it's a
relative index on that camera's own distribution. So the slide removes exactly the thing
that makes the cross-camera results legitimate.

### The fix: change the Metric row to two rows

Keep the table's shape. Replace the single "Occupancy & congestion score" row with
these two.

**Row A — replace the existing Metric row:**

> **Occupancy**
> `vpf_union` — พื้นที่กล่องรถ ÷ พื้นที่ภาพ
> (union ของกล่อง ไม่นับซ้ำ)

**Row B — insert directly beneath it:**

> **Congestion score**
> `(vpf − ค่ามัธยฐานของกล้องนั้น) ÷ IQR ของกล้องนั้น`
> (เทียบกับพฤติกรรมปกติของกล้องเดียวกัน)

If two rows crowd the table, the shorter option is one cell with two lines:

> **Occupancy → Congestion score**
> `พื้นที่กล่องรถ ÷ พื้นที่ภาพ` แล้วแปลงเป็น `(vpf − median) ÷ IQR` **ต่อกล้อง**

### The sentence to say out loud

This matters more than the table, because it is the line that earns the cross-camera
claims:

> "Occupancy is how much of the image is covered by vehicle boxes. But a six-lane
> arterial and a small side street never have the same baseline, so we score each frame
> against that camera's own median and spread. The number is how unusually busy *that*
> camera is — not an absolute traffic level."

### Optional: swap the chart for a cleaner figure

Slide 7 currently carries the precision/recall bar chart. `docs/slide_assets/01_occupancy_definition.png`
is a purpose-built replacement that shows the two steps, why step 2 exists, and how to
read the scale. It is 13.0 × 5.4 in at 300 dpi (3900 × 1620 px), white background, deck
palette, no overlapping text.

**Suggested layout:** keep the table on the left third and put this figure on the right
two-thirds, or use it as a full-width strip under the table and move the precision/recall
chart to the Data Quality page where the detector evaluation already lives.

---

## Part 2 — The new Insights slide (component 4)

The deck has no dedicated slide for component 4, which is one of the four scored
components. Component 1 has two slides, component 2 has two, the dashboard has three —
component 4 has none. This is that slide.

### Headline text

> **Insights**
> THREE ANSWERS

### Three numbered takeaways

> **1 — Roads fall into three daily shapes.**
> 47 of 100 cameras peak in the evening, 37 stay busy all day, 16 peak in the morning.
> Stable across 20 random seeds (ARI 1.000).

> **2 — The evening is the busiest hour, and weekends are quieter.**
> Network occupancy peaks at 17:00. Weekend runs at 0.78× weekday — but one Saturday and
> one Sunday only.

> **3 — Rain cannot be shown to matter here.**
> The estimate flips sign when one weather cell or one date is dropped. Rainfall is
> sampled a median 3.34 km from the camera, so this is a measurement limit, not a null
> result.

### The one caveat line the slide must carry

> ข้อจำกัด: ข้อมูล 7 วัน · 0.78 เท่าคำนวณจาก ส.-อา. อย่างละวัน · ฝนยังสรุปไม่ได้

### Assets, and where each goes

All three are 300 dpi, white background, deck palette, verified free of overlapping
or clipped text.

| File | Size | What it shows | Placement |
|---|---|---|---|
| `02_insight_archetypes.png` | 13.2 × 5.6 in | Mean profile per archetype (with individual cameras faint behind), the 100-camera map coloured by class, and the weekend ÷ weekday bars | Full width, upper half |
| `03_insight_peak_weekend.png` | 11.4 × 4.6 in | Hourly network occupancy, 17:00 highlighted in red with the value printed | Left half, lower band |
| `04_insight_rain.png` | 12.0 × 4.8 in | β for the primary specification plus all 16 leave-one-out drops; the two sign reversers in red | Right half, lower band |

If one slide is too tight for three figures, split into two slides: "Insights — what the
patterns are" (asset 02) and "Insights — the negative result" (assets 03 + 04). That takes
the deck to 16 slides, which is still fine for 15 minutes because the video runs the deck
faster than a live talk.

### Numbers on these charts, and where they come from

Every value is recomputed from the committed artefacts, not typed in:

| Shown | Value | Source |
|---|---|---|
| Archetype sizes | 16 / 37 / 47 | `data/camera_clusters.csv` |
| Peak hour | 17:00, mean vpf 0.113 | recomputed, per-camera hourly mean then averaged |
| 06:00 trough | 0.057 | same |
| Weekend ÷ weekday | 0.71 / 0.83 / 0.77 (median 0.778) | recomputed, per camera then median |
| Cameras quieter at weekend | 15/16, 27/37, 40/47 | same computation |
| Rain β primary | −0.00037, t = −0.49 | `data/rain_diagnostics_v2_output.txt` |
| Sign flips | cell 13.743_100.579 → +0.00066; 29 Aug → +0.00141 | same file |
| Rain cell distance | median 3.34 km | `data/followup_cell_distance_summary.json` |
| Seed stability | ARI 1.000, 20 seeds | `data/clustering_report.txt` |

One caution if you quote 83/100 anywhere: that number on slide 9 does **not** reproduce
— it is 82/100 on mean vpf. The per-archetype splits above (15+27+40 = 82) follow the
reproducible definition, so if slide 9 keeps 83 it will contradict this slide.

---

## Part 3 — Canva specifics

- Paper is `#F0F0E8`, so all four PNGs have white backgrounds. Either set the image
  background to the paper colour in Canva, or lay the figures on a white card like the
  other panels on slides 8–15 — the existing deck already does this, so match that.
- Font in the deck appears to be a humanist sans for headings. The charts use DejaVu
  Sans, which renders close enough that no one will notice; but if you want exact
  consistency, change `font.family` in the generator script and re-run.
- Regenerate anything with:
  `.venv/bin/python /home/user01/.hermes/cache/scratch/make_slide_assets.py`
- The generator reads live parquet and the rain diagnostics text file, so the numbers
  cannot silently drift from the repo.

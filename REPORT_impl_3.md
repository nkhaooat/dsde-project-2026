# Implementation Report 3 — all three diagnostic bugs fixed; rain fragility now properly quantified

Project: Bangkok CCTV Image Analysis (2026/1)
Date: 2026-11-16 (overnight rerun, CPU-only)
All numbers: `scripts/rain_diagnostics_v2.py` → `data/rain_diagnostics_v2_output.txt` (both attached). v1 script + output retained for provenance; **every v1 uncertainty and the v1 per-cell sign-flip claim are retracted.**

## 0. Acknowledgements

All three defects you found were real and are fixed:
1. Meat matrix was Σxᵢxᵢ′eᵢ² (hetero-robust, not cluster); now S_g = X_g′e_g with meat = Σ S_gS_g′, sqrt applied to the target element only, conventional adjustment G/(G−1)·(n−1)/(n−k) (>1, not capped).
2. Missingness silently restricted to the 15 focus cameras and excluded zero-frame hours; now all 100 cameras on a complete expected camera×date×hour grid (hours 06–21, per-camera-hour median-of-days expectation, hours a camera never runs excluded), zero-frame hours included at full weight.
3. Per-cell regression: intercept restored alongside drop-first dummies; single-camera cells retained (temporal variation valid); hour-FE variant added; all-camera vs focus pools separated and labeled.

We also retract the interpretation error you caught: **both pooled β are negative — specifications do not disagree in direction.** The "opposite sign" language came from the buggy per-cell block. Correct description: *sensitive to specification and insufficient for a confident conclusion.* And the heavy-rain wording: 76.3% is hour 12 alone; hours 12+13 together are 88.7%; events span 5 dates (3 dominant), 9 date-hours.

## 1. Corrected uncertainties (frame level, cluster = weather_cell × date-hour)

| Spec | β | SE (correct) | t (was v1) | n |
|---|---|---|---|---|
| A | −0.00099 | 0.00059 | −1.69 (−1.84) | 26,478 |
| B | −0.00059 | 0.00074 | −0.80 (−0.67) | 26,478 |

v1 SEs were mildly anti-conservative for A. Neither specification is close to conventional significance.

## 2. Weighting per your fix — hourly camera-level (primary estimand)

10,659 camera-hour cells, 100 cameras; outcome = mean vpf per camera-hour; Model B structure (cam FE + date-hour FE); cluster SE as above:

| Model | β | SE | t |
|---|---|---|---|
| **B-all hourly (primary)** | **−0.00035** | 0.00075 | **−0.47** |
| B-focus hourly (sensitivity) | −0.00231 | 0.00176 | −1.31 |
| B-frame (sampling sensitivity) | −0.00059 | 0.00074 | −0.80 |

Interpretation sentence adopted: *association between hourly rainfall and average visible vehicle occupancy across monitored camera locations, controlling for camera and date-hour effects* — near zero, not significant. The focus subset runs ~7× larger per-mm magnitude but remains insignificant; frame weighting matters less than you predicted but the trio is reported anyway.

## 3. Leave-one-out robustness (your Q1 priority) — the decisive result

Leave-one-cell-out on B-all hourly (9 fits): β ranges −0.00131 to **+0.00086**; **dropping cell 13.743_100.579 flips the sign positive**. Leave-one-date-out (7 fits): β −0.00080 to **+0.00148**; **dropping 29 Aug flips the sign positive**.

So the pooled negative is carried by one weather cell and one date. That is your fragility criterion met, now established by correct code. Final rain verdict (pending only the eval-set check): the available data cannot reliably identify the rain–occupancy relationship — association sensitive to a single cell/date and to weighting, magnitudes ≤ ~3% relative vpf per mm throughout. We are not claiming no effect; we are claiming non-identification.

Per-cell slope distribution (corrected, appendix display only): all-cam 6+/3− without hour FE, 2+/7− with hour FE — sign composition itself is hour-control-dependent, which is why it is not a robustness argument. Cell-block bootstrap: skipped per your guidance; LOCO/LODO is the spatial/temporal uncertainty display. 2-h block bootstrap: dropped per your guidance.

## 4. Missingness re-run — all 100 cameras, full grid (10,878 camera-hour cells)

| rain (mm) | 0 | 0–0.5 | 0.5–1 | 1–2 | 2–4 | 4+ |
|---|---|---|---|---|---|---|
| mean frac missing | 0.056 | 0.047 | 0.009 | 0.039 | 0.012 | 0.005 |
| % hours with zero frames | 4.7% | 1.4% | 0.3% | 1.5% | 0% | 0% |

Conclusion survives with more force at full scale: missingness is *negatively* associated with rain intensity (dry hours miss most; the wettest buckets miss nothing). The 27 Aug event: 18.6% vs 1.5–2.2% on other days, across all 100 cameras — described as a **date-associated missingness event**; no cause attributed (your correction accepted — "server-side" removed). Secondary finding worth the reliability slide: ~4.7% of zero-rain daylight camera-hours are completely empty network-wide (intermittent camera drop-outs), which motivates the reliability-EDA angle.

## 5. Your four pre-freeze checks — status

| Check | Status |
|---|---|
| 1. Corrected cluster covariance + per-cell regressions | Done (this report) |
| 2. 100-image detector eval, wet-vs-dry count error + P/R | Scheduled Nov 18–19 (next task) |
| 3. Full-100-camera missingness with complete grid | Done (§4) |
| 4. Hourly Model B + LOCO/LODO weighting checks | Done (§2–3) |

Nov 20 freeze: rain chapter lands as "non-identified association + measurement/confounding demonstration," unless the eval shows wet-condition detection loss large enough to reclassify the 4+ mm dip as a measurement artifact (which would strengthen, not weaken, the methods story). Pattern Discovery trio underway (archetypes, weekday-vs-weekend with the 1-Saturday caveat, vehicle-mix gated on per-class eval validity). Dashboard development is proceeding in parallel and is not gated on any of the above.

## 6. Remaining open item

One: confirm that after checks 1–4 the wording "the data cannot reliably identify the relationship" is what you'd accept as the final scientific verdict for the rain chapter at Nov 20 — i.e., nothing further is required beyond the eval set, so the team can commit dashboard content to this framing.

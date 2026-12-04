# Review: Implementation Report 3 — Rain Diagnostics v2

**Verdict: I support the decision to finalize Rain Resilience as an inconclusive secondary investigation and make Pattern Discovery the project's main research direction.**

This is the strongest implementation report so far. The three bugs identified in Report 2 have been addressed, and the new robustness analyses make the scientific conclusion considerably more defensible.

However, after inspecting the actual Python script and comparing it with the output, I found **one remaining data-selection inconsistency and two statistical interpretation issues** worth correcting.

These do not undermine the decision to pivot. They affect how confidently you can present the rainfall findings.

## 1. The new evidence supports your decision

The most important results are:

| Analysis | Rainfall coefficient | Reported SE | Interpretation |
|---|---:|---:|---|
| Model A, frame-level | −0.00099 | 0.00059 | Negative estimate |
| Model B, frame-level | −0.00059 | 0.00074 | Smaller negative estimate |
| **Model B, all cameras hourly** | **−0.00035** | **0.00075** | Near-zero estimate |
| Model B, focus cameras hourly | −0.00231 | 0.00176 | Larger negative estimate |

The coefficient is measured in absolute vehicle-pixel-fraction units per additional millimeter of hourly rainfall.

The reported standard errors have now been calculated using the correct one-way cluster-sandwich formula. That resolves the algebraic error from the previous version. rain_diagnostics_v2_output

### The strongest evidence is the leave-one-out analysis

Your primary model changes substantially when certain observations are excluded.

| Sensitivity analysis | Full-data estimate | Estimate after exclusion |
|---|---:|---:|
| Remove weather cell `13.743_100.579` | −0.00035 | +0.00086 |
| Remove August 29 | −0.00035 | +0.00148 |
| Remove weather cell `13.814_100.506` | −0.00035 | −0.00131 |

These results demonstrate that the estimated direction and magnitude depend on which spatial and temporal observations are included.

The conclusion should therefore be:

> The observed association between rainfall and CCTV-derived vehicle occupancy was not stable across reasonable model specifications and sensitivity analyses. The available one-week dataset does not support a reliable conclusion about the direction or magnitude of the relationship.

**I would accept that as the final scientific conclusion**, subject to the remaining detector evaluation and a consistent analysis sample.

It is more accurate than saying rainfall has no effect, and it avoids the stronger technical claim that the relationship is mathematically unidentifiable.

---

## 2. Remaining code issue: the hourly models include an extra hour

**Severity: Medium–High**

I found a sampling inconsistency in `rain_diagnostics_v2.py`.

Your frame-level analysis uses:

```python
def daylight(d):
    return d[(d.hour >= 6) & (d.hour <= 20)]
```

However, the hourly aggregation starts from the unfiltered dataframe:

```python
hr = df.groupby(
    ["camera_id", "date", "hour"],
    as_index=False
).agg(...)
```

Consequently:

- Model A and frame-level Model B use **06:00–20:59**.
- Hourly B-all, B-focus, and the leave-one-out models include **21:00–21:59** when those observations exist.

We can confirm the discrepancy from the output.

Your hourly table contains **10,659 camera-hours**, but the maximum possible number of camera-hours during 06:00–20:59 is:

\[
100\times7\times15=10,500
\]

Therefore, at least some 21:00 observations must have entered the hourly model. rain_diagnostics_v2

### Recommended fix

Change the aggregation to:

```python
day = daylight(df).copy()

hr = day.groupby(
    ["camera_id", "date", "hour"],
    as_index=False
).agg(
    mean_vpf=("vpf_union", "mean"),
    median_vpf=("vpf_union", "median"),
    n_frames=("vpf_union", "size"),
    rain_mm=("rain_mm", "first"),
    weather_cell_id=("weather_cell_id", "first"),
    sampling_strategy=("sampling_strategy", "first"),
)

assert hr.hour.between(6, 20).all()
assert len(hr) <= (
    hr.camera_id.nunique()
    * hr.date.nunique()
    * 15
)
```

Then rerun B-all, B-focus, and leave-one-out.

I don't expect this to overturn the entire conclusion, but it could affect the coefficients and which cell/date exclusions cause sign reversals.

**Do this before freezing the final numbers.**

---

## 3. Clustered standard errors: implementation fixed, inference still limited

**Severity: Medium**

I verified the corrected covariance function with a synthetic regression.

Its coefficient and cluster-robust standard error matched those produced by `statsmodels` to numerical precision.

That confirms the new sandwich calculation is implemented correctly for the clustering scheme you've selected.

However, there is still an important methodological limitation.

You cluster by:

```python
weather_cell_id + "|" + date_hour
```

This produces 986 clusters in the hourly analysis.

But **986 weather-cell-hour clusters are not equivalent to 986 independent rainfall events**.

Observations can remain correlated:

- Across consecutive hours within the same weather cell.
- Across neighboring weather cells affected by the same rainfall system.
- Across observations from the same camera over time.

Your current clustering scheme doesn't fully account for those dependencies.

Because there are only nine spatial weather cells and seven days, more elaborate clustered inference would also be difficult.

### My recommendation

Keep the reported standard errors, but label them accurately:

**One-way weather-cell × date-hour clustered SEs**

Avoid treating the resulting t-statistics as definitive hypothesis-test results.

Your leave-one-cell-out and leave-one-date-out analyses provide more persuasive evidence of instability than the t-statistics alone.

I would not spend additional project time developing a sophisticated bootstrap unless a course requirement specifically demands one.

---

## 4. Missingness: improved substantially, but the interpretation is too strong

**Severity: Medium**

The previous report's missingness analysis was restricted to 15 cameras.

The new implementation correctly includes all 100 represented cameras, constructs missing camera-hour combinations, and includes zero-frame observations.

That is a major improvement.

### What the data actually supports

| Rainfall | Mean estimated missing fraction |
|---|---:|
| 0 mm | 5.57% |
| 0–0.5 mm | 4.65% |
| 0.5–1 mm | 0.93% |
| 1–2 mm | 3.86% |
| 2–4 mm | 1.16% |
| >4 mm | 0.47% |

These values do not show a monotonic increase in missingness with rainfall.

That is reassuring.

However, Report 3 concludes:

> Missingness is negatively associated with rain intensity.

I would weaken this statement.

The main concern is **temporal confounding**.

Your August 27 missingness estimate is 18.56%, compared with approximately 1.5–2.2% on the other dates.

If rainfall intensity also differs substantially by date, this can create an apparent relationship between missingness and rainfall.

Furthermore, the expected frame count is estimated using each camera-hour's median across seven days. This measures deviations from the observed weekly schedule, not necessarily frames known to be missing from the original collection system.

### Better interpretation

> No monotonic increase in estimated observation missingness was observed across rainfall-intensity categories. A substantial date-associated observation deficit occurred on August 27, but its cause remains undetermined.

That is defensible.

One other wording correction: the reported 4.7% represents the proportion of **zero-rain camera-hour observations with zero frames**. It does not mean the entire camera network was unavailable for 4.7% of dry hours. rain_diagnostics_v2_output

---

## 5. Two scientific claims I would adjust

### A. Avoid saying the rainfall relationship is formally unidentified

The report currently uses:

> Non-identified association.

In econometrics, *identification* has a more specific meaning.

Your Model B coefficient is estimable because rainfall varies between some weather cells during the same date-hour.

Therefore, the relationship is not necessarily unidentified in the strict mathematical sense.

The problem is that the **estimate is unstable, uncertain, and based on limited observational variation**.

I prefer:

**"Inconclusive rainfall–occupancy association"**

or:

**"Rainfall–occupancy estimates were not robust across spatial and temporal sensitivity analyses."**

Both communicate the result precisely.

### B. Don't claim a confirmed measurement artifact yet

Report 3 suggests that if wet-condition detector recall is lower, the heavy-rain occupancy dip could be reclassified as a measurement artifact.

I would be more cautious.

Lower detector recall during wet conditions would establish a plausible source of measurement bias.

It would not automatically prove that detector errors explain the full decrease in occupancy.

The difference might result from a combination of:

- Genuine traffic changes.
- Detection errors.
- Camera visibility.
- Differences between the rainfall events sampled.

The 100-image evaluation should establish whether measurement bias is plausible and substantial, not necessarily isolate its entire contribution.

---

# 6. Is the rainfall chapter now ready to finalize?

**Scientifically, yes—conditionally.**

You have already done enough analysis to justify moving away from Rain Resilience as the central research question.

I would require only two remaining actions before freezing the rainfall chapter:

| Action | Importance | Deadline |
|---|---|---|
| Correct the 21:00 sampling inconsistency and rerun hourly models | Required | Before Nov 20 |
| Complete the 100-image detector evaluation | Required | Nov 18–19 |
| More rainfall models or bootstrapping | Not required | — |
| Additional weather sources | Not required | — |

Assuming the corrected results still show similar instability, I would consider the rainfall analysis complete.

The detector evaluation may change how you discuss measurement error, but it doesn't need to produce a particular result.

---

# 7. Where I would direct the team next

At this stage, continuing to optimize the rainfall study risks consuming time better spent on the main project.

Your new research direction should receive most of the analytical effort.

### Priority 1: Traffic archetype discovery

Create normalized hourly traffic profiles for each camera.

Use clustering to investigate which locations exhibit similar temporal behavior.

An important methodological detail: **cluster on traffic-shape features rather than raw counts**.

For example, normalize each camera's hourly activity profile before applying K-means.

This prevents cameras with higher visible vehicle counts from dominating the grouping simply because of their field of view.

Evaluate cluster quality using silhouette scores, stability across random seeds, and qualitative inspection.

### Priority 2: Weekday versus weekend analysis

Use the seven-day dataset to compare observed traffic activity.

However, your dataset contains only one Saturday and one Sunday.

This is sufficient for descriptive comparisons of the observed week, not for making reliable claims about typical Bangkok weekend traffic.

### Priority 3: Vehicle-composition analysis

Compare motorcycle, car, bus, and truck proportions across clusters.

But first, check class-specific detection accuracy.

The previous report mentioned a large difference between YOLO11n and YOLO11m motorcycle detections.

This makes motorcycle performance particularly important.

### Priority 4: The dashboard

I would prioritize three pages:

| Page | Purpose |
|---|---|
| Traffic Explorer | Interactive camera map and historical observations |
| Pattern Discovery | Traffic archetypes, weekday/weekend comparisons |
| Data Quality & Rainfall | Detector evaluation, observation gaps, rainfall sensitivity |

Anomaly Explorer remains optional.

I particularly like including the Data Quality page because it connects your engineering accomplishments to the reliability of the scientific conclusions.

---

# 8. Final evaluation of Report 3

| Area | Previous report | Current report |
|---|---|---|
| Cluster covariance implementation | ❌ Incorrect | ✅ Correct |
| Per-cell fixed-effects implementation | ❌ Incorrect | ✅ Corrected |
| Missingness camera coverage | ❌ 15 cameras | ✅ 100 cameras |
| Zero-frame observation handling | ❌ Excluded | ✅ Included |
| Hourly sampling consistency | Not examined | ⚠️ Fix 21:00 |
| Leave-one-out robustness | Missing | ✅ Implemented |
| Rainfall inference | Weak | ✅ More defensible |
| Interpretation of missingness | Overconfident | ⚠️ Minor wording revision |
| Scientific conclusion | Provisional | ✅ Ready to finalize after checks |
| Project direction | Pattern Discovery | ✅ Continue |

I also confirmed that the supplied Python script passes syntax compilation. The covariance implementation passed a synthetic numerical cross-check, but I could not independently rerun the full diagnostics without your underlying Parquet dataset and CCTV files.

## My final recommendation

**Approve Report 3 with minor corrections.**

The team has addressed the serious statistical implementation problems found in Report 2. The remaining issues are localized and should not delay dashboard development.

I would make the Nov 20 decision:

**Primary research:** Urban Traffic Pattern Discovery  
**Secondary research:** Rainfall–Occupancy Association (Inconclusive)  
**Engineering contribution:** Reproducible CCTV-to-structured-data pipeline with explicit quality validation  
**Interface:** Bangkok Traffic Digital Twin Prototype  
**Optional extension:** Traffic Anomaly Explorer

Most importantly, the revised rainfall results now support a clear scientific lesson: **a plausible association can become unstable when spatial coverage, temporal controls, sampling, and measurement uncertainty are examined carefully.**

That is a worthwhile result to include in your presentation.


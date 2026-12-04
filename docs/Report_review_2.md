# Review: Implementation Report 2 — Rain Diagnostics

**Overall verdict: The decision to make Pattern Discovery the primary project direction is sensible. However, I found three important bugs in `rain_diagnostics.py` that need correction before the statistical results can be considered reliable.**

I reviewed all three files:
- `REPORT_impl_2.md`
- `rain_diagnostics.py`
- `rain_diagnostics_output.txt`

This time, I examined the actual Python implementation rather than relying only on the reported results.

## 1. What the new results tell us

Your team has made meaningful progress.

| Finding | Reported result | My assessment |
|---|---|---|
| Focus cameras | 15 cameras across 5 weather cells | Confirmed by diagnostic output |
| Wet/dry spatial contrast | 22 of 103 daylight date-hours | Useful but limited |
| Model A rainfall coefficient | −0.00099 | Point estimate is provisionally usable |
| Model B rainfall coefficient | −0.00059 | Point estimate is provisionally usable |
| Heavy-rain observations | 469 frames across 9 date-hours | Strong evidence of limited event diversity |
| Rainfall robustness | Inconclusive | Reasonable provisional conclusion |
| Primary project direction | Pattern Discovery | **I support the pivot** |

The important finding is that both models estimate a negative rainfall association, but Model B's estimated magnitude is smaller. The rain relationship therefore appears sensitive to which temporal effects are controlled.

However, the reported standard errors are not correctly cluster-adjusted, so **the current t-statistics of −1.84 and −0.67 should not be used as statistical evidence yet**. rain_diagnostics_output

---

# 2. Three critical implementation issues

## 🔴 Issue 1: Cluster-robust standard errors are calculated incorrectly

**Severity: Critical**

In `rain_diagnostics.py`, lines 102–105:

```python
for _, idx in day.groupby("_cl").indices.items():
    r = resid[idx, None] * Xc[idx]
    meat += r.T @ r
```

This does not calculate the cluster-robust covariance matrix.

Your implementation computes:

\[
\sum_g\sum_{i\in g}x_i x_i^\top \hat\epsilon_i^2
\]

But the cluster-robust sandwich estimator requires:

\[
\widehat{\operatorname{Var}}(\hat\beta)
=
(X^\top X)^{-1}
\left(
\sum_g S_gS_g^\top
\right)
(X^\top X)^{-1}
\]

where:

\[
S_g=\sum_{i\in g}x_i\hat\epsilon_i
\]

The distinction is important: the correct calculation includes covariance between observations within the same cluster.

### Correction

Replace the current implementation with:

```python
cluster_scores = []

for _, idx in day.groupby("_cl").indices.items():
    score = Xc[idx].T @ resid[idx]
    cluster_scores.append(score)

meat = sum(
    np.outer(s, s)
    for s in cluster_scores
)

vcov = XtXi @ meat @ XtXi

se_clustered = np.sqrt(
    max(vcov[-1, -1], 0.0)
)
```

This fixes the algebraic error, but it does not automatically make the inference reliable.

Your clustering scheme treats weather-cell-by-date-hour observations as independent clusters. In reality, neighboring hours and weather cells can remain correlated.

With only nine spatial weather cells and seven observation days, I would treat conventional cluster-robust inference cautiously and supplement it with sensitivity analyses.

There is another bug in the original code:

```python
se_clustered = np.sqrt(XtXi @ meat @ XtXi)[-1, -1]
```

You are applying `sqrt()` to the entire covariance matrix, including potentially negative off-diagonal elements.

That explains the warning:

```text
RuntimeWarning: invalid value encountered in sqrt
```

You only need the square root of the variance for the rainfall coefficient.

Also, your finite-sample adjustment uses:

```python
adj = min(1.0, ...)
```

This incorrectly caps the correction factor at one. A conventional one-way cluster correction is generally greater than one when applicable.

**Action: Correct this before reporting confidence intervals, p-values, or t-statistics.** rain_diagnostics

---

## 🔴 Issue 2: Your missingness analysis is NOT using all 100 cameras

**Severity: Critical**

This is the most important data-validation issue.

The report says:

> Expected-observation grid: 100 cams × 7 days × hours.

But the implementation contains:

```python
cell_of = focus[
    ["camera_id", "weather_cell_id"]
].drop_duplicates()

oc = cell_of.merge(
    oc,
    on="camera_id"
)
```

The `focus` DataFrame contains only your 15 focus cameras.

Consequently, your supposedly full-corpus missingness analysis is restricted to those 15 cameras.

We can verify this directly from the output.

Your reported number of camera-hour observations is:

\[
540+598+170+174+86+29
=
1597
\]

Approximately 1,600 camera-hours is consistent with 15 cameras over seven days, not 100 cameras.

### Correction

Use camera metadata for all cameras:

```python
cell_of = df[
    ["camera_id", "weather_cell_id"]
].drop_duplicates()
```

However, that alone is insufficient.

The current code also constructs the observation table only from camera-date-hour combinations that actually exist.

Therefore, an hour with **zero images** never enters the missingness calculation.

You need to build a complete expected camera × date × hour grid, then left-join the observed counts and fill genuinely absent observations with zero. Define the expected schedule carefully, accounting for the dataset's actual capture window and any documented changes in cadence.

### Why this matters

Your conclusion that rainfall-related missingness is negligible is currently supported only by a restricted and incomplete calculation.

It might still be correct, but it has not been established for the whole dataset.

I would also avoid attributing the August 27 dropout to a server-side problem without logs or another independent diagnostic.

The evidence supports a **date-associated missingness event**, not its underlying cause.

**Action: Recompute missingness using all 100 cameras and a complete expected observation grid.** rain_diagnostics

---

## 🔴 Issue 3: The per-cell slope model does not correctly implement camera fixed effects

**Severity: High**

Your current per-cell implementation is:

```python
xr = sub.rain_mm.values - sub.rain_mm.mean()

Xs = pd.get_dummies(
    sub.camera_id,
    drop_first=True
).values.astype(float)

Xs = np.c_[Xs, xr]

b, _ = ols(
    sub.vpf_union.values.astype(float),
    Xs
)
```

The problem is that you omit the intercept while dropping the first camera dummy.

This does not properly estimate the intended camera-fixed-effects model.

### Correction

Use:

```python
Xs = pd.get_dummies(
    sub.camera_id,
    drop_first=True
).values.astype(float)

Xs = np.column_stack([
    np.ones(len(sub)),
    Xs,
    sub.rain_mm.to_numpy(dtype=float)
])

b, _ = ols(
    sub.vpf_union.to_numpy(dtype=float),
    Xs
)

slopes[cell] = b[-1]
```

For the per-cell comparison, I would also consider including hour-of-day effects. Otherwise, the calculated slopes may primarily reflect changes in traffic over the day.

There's a second inconsistency: the report describes these as estimates across the focus-camera set, but the script loops through:

```python
for cell, sub in day.groupby("weather_cell_id"):
```

Here, `day` was created from the entire fact table, not `focus`.

The output confirms this: it includes weather cells that aren't in the printed focus-camera composition.

Therefore, the reported **5 positive / 2 negative slopes should not currently be interpreted as a reliable robustness result**.

One further correction: a weather cell containing only one camera can still provide a temporal rainfall slope if that camera has sufficient rainfall variation. There is no general statistical requirement to discard it solely because it contains fewer than two cameras. rain_diagnostics

---

# 3. Answers to your three open questions

## Question 1: Per-cell slopes or cell-block bootstrap?

**My preference: leave-one-cell-out sensitivity analysis, followed by a cautiously interpreted bootstrap.**

I would not use the 5-positive/2-negative slope distribution as the primary robustness argument.

First, the existing per-cell regression needs correction. Second, different cells have different numbers of cameras and rainfall observations, so counting positive versus negative slopes gives them equal importance regardless of precision.

I recommend reporting:

| Analysis | Purpose | Priority |
|---|---|---|
| Models A and B | Compare temporal-control specifications | Essential |
| Leave-one-weather-cell-out | Test dependence on individual spatial regions | Essential |
| Leave-one-date-out | Test dependence on individual days and rainfall events | Essential |
| Cell-block bootstrap | Explore spatial uncertainty | Optional |
| Per-cell coefficient distribution | Illustrate heterogeneity | Appendix |

The leave-one-cell-out analysis is especially useful.

Run Model B nine times, excluding one weather cell each time.

If excluding one cell changes the estimated rainfall coefficient dramatically, the pooled estimate is fragile.

A bootstrap resampling the nine weather cells can supplement this analysis, but with only nine spatial units, the resulting confidence intervals may be unstable.

I would **not prioritize a two-hour block bootstrap**. It may preserve short-term dependence, but it won't adequately represent correlations lasting across an entire day or rainfall system.

For this assignment, transparent sensitivity analyses are more valuable than an impressive-looking but potentially unreliable confidence interval.

## Question 2: Should Model B use all 100 cameras?

**Yes, with one important modification: aggregate or weight observations so that your inference sampling strategy doesn't unintentionally determine the statistical results.**

Your 15 focus cameras were sampled more frequently than the remaining 85 cameras.

If you regress directly on all 26,478 individual frames, cameras with more observations receive greater weight.

That may be acceptable for a frame-weighted estimand, but it is not equivalent to giving each camera equal importance.

I recommend creating a secondary analysis table:

```text
camera_id
date
hour
mean_vpf_union
median_vpf_union
rain_mm
weather_cell_id
n_frames
sampling_strategy
```

Then estimate Model B using **one camera-hour observation per available camera-hour**, giving each equal weight initially.

This produces a clear interpretation:

> The association between hourly rainfall and average visible vehicle occupancy across monitored camera locations, controlling for camera and date-hour effects.

Run three versions:

| Model | Data | Role |
|---|---|---|
| B-all | All 100 cameras, aggregated hourly | Primary |
| B-focus | 15 focus cameras, aggregated hourly | Sensitivity |
| B-frame | Original frame-level dataset | Sampling sensitivity |

An additional comparison restricted to the weather cells represented by focus cameras could help separate sampling effects from changes in geographic coverage.

One correction to the report: Model B-all doesn't simply inherit more of the 22 mixed focus-camera hours. It can potentially use additional spatial rainfall contrasts from the full 100-camera network.

**My verdict: B-all as primary is reasonable after fixing weighting and inference.**

## Question 3: What else is needed before accepting an inconclusive rain result?

I would require four checks:

1. **Correct the cluster-covariance and per-cell regression implementations.** Recalculate the reported uncertainties and slopes.
2. **Run the 100-image detector evaluation.** Report wet-versus-dry vehicle-count error alongside precision and recall, not just aggregate detection accuracy.
3. **Recompute missingness across all 100 cameras.** Include completely absent camera-hour observations and verify whether the August 27 missingness pattern is widespread.
4. **Run the aggregated-hourly Model B and leave-one-date/cell-out analyses.** Determine whether the negative coefficient survives reasonable changes in weighting and sample composition.

After these checks, an inconclusive result is entirely acceptable.

Importantly, **you do not need to prove that rainfall has no effect**.

The scientifically appropriate conclusion may simply be that the available data cannot reliably identify its relationship with observed vehicle occupancy.

---

# 4. Two smaller corrections

### Heavy-rain composition

The output shows:

- 358 frames at hour 12.
- 58 frames at hour 13.
- 469 heavy-rain frames total.

Therefore:

\[
358/469=76.3\%
\]

But:

\[
(358+58)/469=88.7\%
\]

The report states that 76% occurred at 12:00–13:00.

That figure corresponds to the **12:00–12:59 hour**, not the combined 12:00 and 13:00 hourly buckets.

It's a small wording issue, but worth correcting. rain_diagnostics_output

### Rainfall-model interpretation

The report says the estimates change substantially between specifications.

That's fair regarding magnitude, but remember:

\[
\beta_A=-0.00099
\]

\[
\beta_B=-0.00059
\]

**Both remain negative.** Their signs do not reverse.

The opposite-sign per-cell summary is not currently reliable because of the regression implementation issue.

I would therefore describe the evidence as *sensitive to specification and insufficient for a confident conclusion*, rather than claiming that the correctly estimated models disagree in direction.

---

# 5. My recommendation for the project going forward

Despite the statistical corrections, I support the decision recorded in Report 2:

**Primary:** Bangkok Traffic Pattern Discovery  
**Secondary:** Rainfall association and measurement limitations  
**Optional:** Anomaly Explorer

Your implementation report also confirms that the group registration was completed with five members, so that administrative requirement is covered. REPORT_impl_2

For Pattern Discovery, I would now concentrate on producing three strong results:

**Traffic archetypes:** Cluster cameras using their normalized hourly profiles and investigate whether the resulting groups correspond to road types or geographic characteristics.

**Weekday/weekend comparison:** Examine differences in observed vehicle activity, while explicitly acknowledging that the dataset includes only one Saturday and one Sunday.

**Vehicle composition:** Compare car, motorcycle, bus, and truck proportions across camera clusters, subject to the detector's class-specific validation results.

Together, these offer a coherent analytical narrative even if the rainfall investigation remains inconclusive.

## Final assessment

| Component | My verdict |
|---|---|
| Core CCTV pipeline | Strong |
| Rainfall-data integration | Good |
| Fixed-effects model definitions | Correct |
| Clustered standard errors | ❌ Needs correction |
| Per-cell slope analysis | ❌ Needs correction |
| Full-dataset missingness | ❌ Needs correction |
| Rainfall interpretation | Sensible, but provisional |
| Pivot to Pattern Discovery | ✅ Recommended |
| Overall implementation direction | ✅ Continue |

**The three coding issues are important, but they are localized fixes—not reasons to redesign the project.**

I would correct the diagnostic script, complete the detector evaluation, and run the robustness checks. Meanwhile, the other team members can continue developing the Pattern Discovery dashboard.

My main advice is to spend most of the remaining project time on producing convincing visualizations and validated insights. The data engineering has already provided substantial material for the presentation.

**Bottom line:** Keep the new headline. Fix the statistical diagnostics before publishing their results, but don't let the rainfall analysis delay the main dashboard or the December 6 submission.

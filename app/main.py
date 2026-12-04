"""Bangkok Traffic Intelligence — Digital Twin Prototype.
Run: .venv/bin/streamlit run app/main.py
"""
import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _data import (CLUSTER_COLORS, CLUSTER_NAMES, CLUSTER_ORDER, DATA, ROOT,  # noqa: E402
                   frame_caption, load_calendar, load_cameras, load_dash_csv,
                   load_detector_eval, load_external_stats, load_facts, load_followups,
                   load_hourly, load_profile, profile_z)

st.set_page_config(page_title="Bangkok Traffic Intelligence", page_icon="🚦",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
  .block-container {padding-top: 2rem; padding-bottom: 1rem; max-width: 1500px;}
  h1 {font-size: 1.7rem !important; margin-bottom: 0 !important;}
  .sub {color:#666; font-size:0.85rem; margin-top:-0.4rem;}
  div[data-testid="stMetricValue"] {font-size:1.3rem;}
</style>""", unsafe_allow_html=True)

facts = load_facts()
cams = load_cameras()
hourly = load_hourly()
prof = load_profile()

ALL_DATES = sorted(facts.date.unique())
DOW_OF = dict(zip(pd.to_datetime(facts.date).dt.strftime("%Y-%m-%d"),
                  pd.to_datetime(facts.date).dt.day_name().str[:3]))

st.sidebar.title("🚦 Traffic Intelligence")
st.sidebar.caption("Bangkok CCTV · 25–31 Aug 2026 · 100 cameras")
page = st.sidebar.radio("Page", ["Traffic Explorer", "Pattern Discovery",
                                 "Data Quality & Rainfall"], label_visibility="collapsed")
st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Digital twin prototype** — 10-min static snapshots from one fixed camera view per "
    "location. Counts are *visible vehicles in frame*, not calibrated traffic volume. "
    "Cluster assignment uses shape-normalized profiles (FOV removed).")

# ---------------------------------------------------------------- Traffic Explorer
if page == "Traffic Explorer":
    st.title("Traffic Explorer")
    st.markdown('<div class="sub">Where is the network busy, and when? '
                'Colour = observed occupancy (vpf, this hour) · shape = traffic archetype.</div>',
                unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1.5])
    with c1:
        date = st.select_slider("Date", options=ALL_DATES, value=ALL_DATES[0],
                                format_func=lambda d: f"{DOW_OF.get(d, '')} {d[5:]}")
    with c2:
        hour = st.slider("Hour", 6, 20, 17)
    with c3:
        metric = st.selectbox("Colour by", ["Occupancy (vpf)", "Congestion z", "Vehicle count"])
    with c4:
        show = st.multiselect("Archetype", CLUSTER_ORDER,
                              default=CLUSTER_ORDER,
                              format_func=lambda k: CLUSTER_NAMES[k])

    snap = hourly[(hourly.date == date) & (hourly.hour == hour)]
    cal = load_calendar()
    crow = cal[cal.date_thai == date]
    if len(crow):
        crow = crow.iloc[0]
        evs = str(crow.get("verified_scheduled_events", "") or "").strip()
        hol = str(crow.get("holiday_status", "") or "NONE_LISTED_IN_CHECKED_CALENDARS")
        bits = []
        if hol and hol != "NONE_LISTED_IN_CHECKED_CALENDARS":
            bits.append(f"🏛 {hol.replace('_', ' ').title()}")
        if evs and evs != "NONE_VERIFIED_NOT_PROOF_OF_ABSENCE":
            bits.append(f"📅 {evs}")
        bits.append("School: Patana in term · Shrewsbury: "
                    + str(crow.get("shrewsbury_status", "")).replace("_", " ").lower())
        st.caption(" · ".join(bits))
    m = cams.join(snap.set_index("camera_id")[["mean_vpf", "congestion", "n_total", "n_frames"]],
                  how="left")
    m = m[m.cluster.isin(show)]
    col = {"Occupancy (vpf)": "mean_vpf", "Congestion z": "congestion",
           "Vehicle count": "n_total"}[metric]
    m = m.dropna(subset=[col])

    sizes = 9 + 16 * (m[col] - m[col].min()) / (m[col].max() - m[col].min() + 1e-9)
    fig = go.Figure()
    for k in CLUSTER_ORDER:
        s = m[m.cluster == k]
        if s.empty:
            continue
        fig.add_trace(go.Scattermap(
            lat=s.latitude, lon=s.longitude, mode="markers",
            marker=dict(size=sizes.loc[s.index], color=CLUSTER_COLORS[k], opacity=0.85),
            name=f"{CLUSTER_NAMES[k]} (n={int((cams.cluster == k).sum())})",
            text=[f"<b>{r.camera_id} · {r['name']}</b><br>{r[col]:.3f} {metric.lower()}"
                  f"<br>{int(r.n_frames) if pd.notna(r.n_frames) else 0} frames this hour"
                  for _, r in s.iterrows()],
            hovertemplate="%{text}<extra></extra>"))
    fig.update_layout(
        map_style="carto-positron",
        map_center=dict(lat=float(cams.latitude.mean()), lon=float(cams.longitude.mean())),
        map_zoom=10.6, margin=dict(l=0, r=0, t=0, b=0), height=520,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0))
    st.plotly_chart(fig, width="stretch")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Cameras reporting", f"{m[col].notna().sum()}/100")
    k2.metric("Mean occupancy", f"{m.mean_vpf.mean():.3f}")
    k3.metric("Mean vehicles/frame", f"{m.n_total.mean():.1f}")
    snapf = facts[(facts.date == date) & (facts.hour == hour)]
    k4.metric("Rain that hour (cells wet)",
              f"{snapf[snapf.rain_mm >= 0.1].weather_cell_id.nunique()}/"
              f"{snapf.weather_cell_id.nunique()}")

    st.markdown("#### Camera detail")
    pick = st.selectbox("Camera", sorted(m.index.astype(str).tolist()),
                        format_func=lambda c: f"{c} — {cams.loc[c, 'name'][:60]}")
    row = cams.loc[pick]
    d1, d2 = st.columns([2, 1.3])
    with d1:
        h = hourly[hourly.camera_id == pick]
        day = h[h.date == date].sort_values("hour")
        fig2 = go.Figure()
        fig2.add_bar(x=day.hour, y=day.mean_vpf, name="this day",
                     marker_color=CLUSTER_COLORS.get(int(row.cluster), "#888"))
        base = h.groupby("hour").mean_vpf.median()
        fig2.add_scatter(x=base.index, y=base.values, name="camera median (all week)",
                         line=dict(color="#333", dash="dot"))
        fig2.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0),
                           xaxis_title="hour", yaxis_title="occupancy (vpf)",
                           legend=dict(orientation="h", y=1.15))
        st.plotly_chart(fig2, width="stretch")
        st.caption(f"Archetype: **{row.cluster_name}** · peak hour {int(row.profile_peak_hour)} "
                   f"· missing camera-hours {row.miss_share:.0%} · "
                   f"lat {row.latitude:.4f} lon {row.longitude:.4f}")
    with d2:
        frames = facts[(facts.camera_id == pick) & (facts.date == date) &
                       (facts.hour == hour)].sort_values("ts")
        if frames.empty:
            st.info("No frame captured for this camera-hour (missing observation — "
                    "not zero traffic).")
        else:
            sel = st.select_slider("Frame", options=frames.index.tolist(),
                                   format_func=lambda i: frames.loc[i, "ts"].strftime("%H:%M"))
            f = frames.loc[sel]
            p = os.path.join(ROOT, f.image_path)
            if os.path.exists(p):
                st.image(p, width="stretch")
            st.caption(frame_caption(f))

# -------------------------------------------------------------- Pattern Discovery
elif page == "Pattern Discovery":
    st.title("Pattern Discovery")
    st.markdown('<div class="sub">Three recurring daily shapes, learned from '
                'shape-normalized occupancy profiles (field-of-view effects removed).</div>',
                unsafe_allow_html=True)

    z = profile_z(prof)
    fig = go.Figure()
    for k in CLUSTER_ORDER:
        idx = cams.index[cams.cluster == k].intersection(z.index)
        if len(idx) == 0:
            continue
        for c in idx:
            fig.add_scatter(x=list(z.columns), y=z.loc[c].values, mode="lines",
                            line=dict(color=CLUSTER_COLORS[k], width=0.7),
                            opacity=0.25, showlegend=False, hoverinfo="skip")
        p = prof.loc[idx].mean()
        zz = (p - p.mean()) / (p.std() + 1e-9)
        fig.add_scatter(x=list(prof.columns), y=zz.values, mode="lines+markers",
                        line=dict(color=CLUSTER_COLORS[k], width=3.5),
                        name=f"{CLUSTER_NAMES[k]} (n={len(idx)})",
                        hovertemplate="hour %{x}: z=%{y:.2f}<extra></extra>")
    fig.update_layout(height=430, xaxis_title="hour of day",
                      yaxis_title="occupancy (z within camera)",
                      margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, width="stretch")

    a, bcol = st.columns([1, 1])
    with a:
        st.markdown("#### Mean profile per archetype")
        tbl = prof.copy()
        tbl["cluster"] = cams.cluster
        agg = tbl.groupby("cluster").mean().round(3)
        agg.index = [f"{CLUSTER_NAMES[k]} ({(cams.cluster == k).sum()})" for k in agg.index]
        st.dataframe(agg, width="stretch")
    with bcol:
        st.markdown("#### Weekday vs weekend (descriptive)")
        st.caption("Only one Saturday and one Sunday in the data — descriptive of this "
                   "week only, not typical Bangkok weekends.")
        f = facts.copy()
        f["daytype"] = f.dow.isin(["Sat", "Sun"]).map({True: "weekend", False: "weekday"})
        ww = (f.groupby(["camera_id", "daytype"]).vpf_union.mean().unstack())
        ww["ratio"] = ww["weekend"] / ww["weekday"]
        ww["cluster"] = cams.cluster
        r = ww.groupby("cluster")["ratio"].median().round(2)
        r.index = [CLUSTER_NAMES[k] for k in r.index]
        st.dataframe(r.to_frame("weekend/weekday median occupancy ratio"),
                     width="stretch")
        st.caption("Ratio computed per camera, then median within archetype.")

    st.markdown("#### Validation")
    v1, v2, v3 = st.columns(3)
    v1.metric("Silhouette (block features, k=3)", "0.541")
    v2.metric("Seed stability (ARI, 20 seeds)", "1.000")
    v3.metric("Cross-representation ARI", "0.236")
    st.caption("Primary partition = am/mid/pm relative-occupancy features. Profile-space "
               "clustering finds the same 3 archetypes but assigns ~ARI 0.24 differently — "
               "reported as a sensitivity note, not hidden.")

    st.markdown("#### External validation — Longdo citywide congestion index")
    ext = load_external_stats()
    hd = load_dash_csv("dash_longdo_hourly.csv")
    fig = go.Figure()
    hd["dt"] = pd.to_datetime(hd.date) + pd.to_timedelta(hd.hour, unit="h")
    fig.add_scatter(x=hd.dt, y=hd.yolo_congestion, name="YOLO congestion (cameras this hour)",
                    line=dict(color="#2E86AB", width=2))
    fig.add_scatter(x=hd.dt, y=hd.longdo_index, name="Longdo index (citywide, 5-min→hourly)",
                    yaxis="y2", line=dict(color="#F18F01", width=2, dash="dot"))
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0),
                      yaxis=dict(title="congestion score"),
                      yaxis2=dict(title="Longdo index", overlaying="y", side="right"),
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, width="stretch")
    c1, c2, c3 = st.columns(3)
    c1.metric("Hourly Pearson r (n=112)", f"{ext['city_hour_correlation']['pearson']:.3f}")
    c2.metric("r, hours with ≥90 cameras (n=103)",
              f"{ext['coverage_ge90_correlation']['pearson']:.3f}")
    c3.metric("r after date+hour demeaning",
              f"{ext['two_way_demeaned_correlation']['pearson']:.3f}")
    st.caption("Longdo congestion index (2,016/2,016 five-minute readings, full week) is a "
               "free citywide signal independent of our pipeline. Strong shared date/hour "
               "rhythm; the demeaned residual (which isolates day-of within-hour deviations) "
               "is weak — a plausibility check, not a speed calibration. Longdo measures "
               "probe-vehicle speeds citywide; cameras see 100 fixed points.")

    st.markdown("#### Camera table")
    st.dataframe(cams.reset_index(drop=True)[["camera_id", "name", "cluster_name",
                                              "profile_peak_hour", "miss_share", "latitude",
                                              "longitude"]]
                 .sort_values(["cluster_name", "camera_id"]).rename(columns={
                     "camera_id": "id", "name": "location",
                     "cluster_name": "archetype", "profile_peak_hour": "peak h",
                     "miss_share": "missing share"}),
                 width="stretch", height=320)

# ------------------------------------------------------- Data Quality & Rainfall
else:
    st.title("Data Quality & Rainfall")
    st.markdown('<div class="sub">What the pipeline validated, and why the rainfall '
                'association is reported as inconclusive.</div>', unsafe_allow_html=True)

    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Frames ingested", "61,319")
    q2.metric("Frames inferenced", f"{len(facts):,}")
    q3.metric("Blank frames excluded", "504")
    q4.metric("Processing errors", "0")

    st.markdown("### Rainfall association — sensitivity is the finding")
    rm = load_dash_csv("dash_rain_models.csv")
    base = rm[rm.spec == "B-all hourly (primary)"].beta.iloc[0]
    fig = go.Figure()
    order = ["B-all hourly (primary)", "B-focus hourly",
             "A: cam+date+hour FE (frame)", "B: cam+date-hour FE (frame)"]
    sub = rm[rm.spec.isin(order)].set_index("spec").loc[order].reset_index()
    fig.add_bar(x=sub.spec, y=sub.beta, marker_color="#2E86AB",
                error_y=dict(type="data", array=1.96 * sub.se, color="#333"),
                name="main specifications")
    lo = rm[rm.spec.str.startswith(("drop cell", "drop date"))]
    fig.add_bar(x=lo.spec, y=lo.beta, marker_color=["#C0392B" if v > 0 else "#7F8C8D"
                                                    for v in lo.beta],
                name="leave-one-out")
    fig.add_hline(y=0, line_color="#000", line_width=1)
    fig.update_layout(height=430, yaxis_title="β (vpf per mm rain/h)",
                      xaxis_title="", margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h", y=1.1), xaxis_tickangle=-35)
    st.plotly_chart(fig, width="stretch")
    st.caption("Bars = one-way weather-cell × date-hour clustered SEs (95%). Red = sign "
               "reverses when one weather cell or one date is dropped. Reported as an "
               "inconclusive association, not an effect estimate.")

    st.markdown("### Missing observations vs rainfall")
    miss = load_dash_csv("dash_missingness.csv")
    md = load_dash_csv("dash_missingness_by_date.csv")
    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_bar(x=miss.bucket.astype(str), y=100 * miss.mean_frac_missing,
                    marker_color="#2E86AB", name="mean estimated missing %")
        fig.add_scatter(x=miss.bucket.astype(str), y=100 * miss.pct_hours_zero_frames,
                        mode="lines+markers", name="hours with zero frames",
                        line=dict(color="#F18F01"))
        fig.update_layout(height=300, yaxis_title="%", xaxis_title="rain bucket (mm/h)",
                          margin=dict(l=0, r=0, t=10, b=0),
                          legend=dict(orientation="h", y=1.2))
        st.plotly_chart(fig, width="stretch")
        st.caption("No monotonic increase with rainfall intensity.")
    with c2:
        md["is27"] = md.date == "2026-08-27"
        fig = go.Figure(go.Bar(x=md.date.str[5:], y=100 * md.mean_frac_missing,
                               marker_color=["#C0392B" if v else "#7F8C8D"
                                             for v in md.is27]))
        fig.update_layout(height=300, yaxis_title="% estimated missing",
                          xaxis_title="date (2026)", margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
        st.caption("27 Aug: date-associated capture deficit (18.6% vs 1.5–2.2%). "
                   "Cause undetermined; 29 Aug was the wettest day but had normal capture.")

    st.markdown("### Detector validation — 100-frame blind check")
    st.caption("Presence/absence labels per class (true/false), not counts — this scores "
               "per-image detection, not count error. n=25 per stratum. "
               "Full report: docs/REPORT_detector_eval.md")
    cA, cB = st.columns([1.35, 1])
    with cA:
        st.image(os.path.join(DATA, "detector_eval_precision_recall.png"),
                 width="stretch")
    with cB:
        dsum = load_detector_eval()
        rows = [{"class": k, "precision": f"{v['precision']:.2f}",
                 "recall": f"{v['recall']:.2f}"}
                for k, v in dsum["per_class_all"].items()]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        st.metric("Truck boxes in frames with no truck",
                  f"{dsum['truck_surplus']} / {dsum['truck_boxes_total']}")
        st.metric("Wet-stratum frames the labeler called dry",
                  f"{dsum['wet_labeler_says_dry']} / 25")
    st.warning(
        "**Two limits found by this check.** (1) False positives are class confusion, not "
        "phantom vehicles: 0 frames labelled empty got a detection, and all 44 truck-FP "
        "frames do contain cars — vans, pickups and sam-lors are labelled truck. Occupancy "
        "and congestion use every box regardless of class, so the headline results are "
        "unaffected; vehicle-mix claims beyond 2-wheel vs 4+-wheel are not supported. "
        "(2) The rain exposure variable does not describe the street: the median camera is "
        "3.34 km from its weather grid-cell centre (max 5.47 km, 79/100 >2 km), so frames "
        "reporting 13.9 mm/h show dry asphalt. No wet-vs-dry detector effect is claimed — "
        "the null must not be read as evidence of absence.")
    st.image(os.path.join(DATA, "detector_eval_truck_confusion.png"),
             width="stretch")

    st.markdown("#### Follow-ups: corrected night split and a defensible vehicle mix")
    fu = load_followups()
    f1, f2 = st.columns([1.15, 1])
    with f1:
        lh = load_dash_csv("followup_lowlight_by_hour.csv")
        fig = go.Figure()
        fig.add_bar(x=lh.hour, y=100 * lh.pct_night_clock, name="clock rule (hour<7 or ≥18)",
                    marker_color="#C0392B")
        fig.add_bar(x=lh.hour, y=100 * lh.pct_dark_sun, name="true darkness (civil twilight)",
                    marker_color="#2E86AB")
        fig.update_layout(height=300, barmode="overlay", yaxis_title="% of frames called night",
                          xaxis_title="hour of day", margin=dict(l=0, r=0, t=10, b=0),
                          legend=dict(orientation="h", y=1.18))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"3,317 frames (12.4%) were 'night' by clock while the sun was up. "
                   f"Under true darkness, zero-detection rises "
                   f"{fu['zero_det_rate_day_sun']*100:.1f}% → {fu['zero_det_rate_night_sun']*100:.1f}% "
                   f"(the old clock split gave 8.3% → 19.9%) — night degradation was "
                   f"understated, not overstated.")
    with f2:
        vm = load_dash_csv("followup_vehicle_mix.csv")
        st.metric("Citywide 2-wheel share (recall-corrected)",
                  f"{fu['mix_citywide_corrected']*100:.1f}%",
                  help="Observed 10.0%; motorcycle recall is 0.34, precision 1.00.")
        st.caption("2-wheel vs 4+-wheel is the only mix split the detector supports — "
                   "car/bus/truck are interchangeable 4+-wheel labels (truck precision 0.24).")
        st.dataframe(vm.assign(share_2wheel_pct=(100 * vm.share_2wheel).round(1))
                       .nlargest(8, "share_2wheel_pct")[["camera_id", "share_2wheel_pct"]]
                       .rename(columns={"camera_id": "camera", "share_2wheel_pct": "% 2-wheel"}),
                     width="stretch", hide_index=True, height=180)
        st.caption(f"Top 8 cameras by 2-wheel share. Per-camera range 0%–"
                   f"{fu['mix_per_camera_max']*100:.0f}%.")

    st.markdown("#### Road hierarchy cross-check (TomTom FRC vs our OSM class)")
    rc1, rc2 = st.columns([1, 1.1])
    with rc1:
        st.dataframe(load_dash_csv("dash_frc_vs_osm.csv"),
                     width="stretch", hide_index=True, height=200)
    with rc2:
        st.metric("Spearman correlation, two hierarchies", "0.526",
                  help="n=96 cameras. TomTom FRC is a commercial road hierarchy; our "
                       "road_class comes from OSM ways.")
        st.caption("Moderate agreement, not validation. The archetype story uses "
                   "'commuter corridor vs arterial' language that assumes a road "
                   "hierarchy, so this is the honest strength of that assumption. "
                   "TomTom's free developer key is Traffic API (real-time) only — every "
                   "historical Traffic Stats endpoint returns 403, so Aug 2026 speeds "
                   "remain unavailable. Full test: docs/REPORT_tomtom_key.md")

    st.markdown("### Flood & citizen-report context (external)")
    t1, t2 = st.columns([1.4, 1])
    with t1:
        td = load_dash_csv("dash_traffy_daily.csv")
        fig = go.Figure(go.Bar(x=td.date_thai.str[5:], y=td.unique_report_timestamp_tickets,
                               marker_color="#2E86AB"))
        fig.update_layout(height=260, yaxis_title="flood complaints (unique tickets)",
                          xaxis_title="date (2026)", margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
        st.caption("Traffy Fondue flood complaints, deduped by ticket_id "
                   "(18,651 obs → 11,004 tickets audited; repeat records were identical — "
                   "timestamp is report time, windows return current state, not history). "
                   "Aug 25 is left-censored before 07:00 Thai.")
    with t2:
        ext = load_external_stats()
        st.metric("Cameras with flood-history candidate match",
                  "39/100 → 67/100 incl. 28 OSM-road discoveries")
        st.metric("Review sheet status", "98 REVIEW · 2 REJECT (awaiting manual accept)")
        st.caption("Review sheet: gap-hunt flood_review_sheet.csv. Only 2 street-flood "
                   "episodes citywide in the CCTV week (Aug 25–31) vs Sep 2026 peak of 161 — "
                   "flood analysis is vulnerability-based, not event-based.")

    st.markdown("### Data engineering (what the pipeline caught)")
    st.dataframe(pd.DataFrame([
        ["Timestamp serialization", "24% of frames corrupted before fix",
         "CSV int round-trip: 07:00:57 → 70057"],
        ["Dead-camera detection", "504 blank frames identified",
         "Pure-white frame stats; excluded from sampling"],
        ["Weather join alignment", "off-by-one on every row",
         "Preceding-hour interval rule verified against minutely data"],
        ["Batch inference integrity", "short-batch desync prevented",
         "len(outs) != len(chunk) → per-image fallback"],
        ["Final fact table", "26,832 rows, 0 errors",
         "Union-box VPF, per-image dims, cluster-robust diagnostics"],
    ], columns=["Control", "Outcome", "Mechanism"]), width="stretch", hide_index=True)

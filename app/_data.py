"""Shared data access for the dashboard. All reads are cached; no diagnostics
recompute at runtime — the app reads parquet + pre-exported CSVs."""
import os

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

CLUSTER_NAMES = {
    0: "Morning-peaked",
    1: "All-day busy",
    2: "Evening-peaked",
}
CLUSTER_COLORS = {0: "#2E86AB", 1: "#A23B72", 2: "#F18F01"}
CLUSTER_ORDER = [0, 1, 2]


@st.cache_data(show_spinner=False)
def load_facts() -> pd.DataFrame:
    df = pd.read_parquet(os.path.join(DATA, "fact_yolo11m.parquet"))
    df["camera_id"] = df.camera_id.astype(str)
    df["ts"] = pd.to_datetime(df["timestamp"])
    df["date"] = df.ts.dt.strftime("%Y-%m-%d")
    df["hour"] = df.ts.dt.hour
    df["dow"] = df.ts.dt.day_name().str[:3]
    return df


@st.cache_data(show_spinner=False)
def load_cameras() -> pd.DataFrame:
    info = pd.read_csv(os.path.join(ROOT, "cctv_info.csv"), dtype={"camera_id": str})
    info = info.rename(columns=str.lower)
    info["name"] = info["location_en"].fillna(info["location"])
    cl = pd.read_csv(os.path.join(DATA, "camera_clusters.csv"), dtype={"camera_id": str},
                     index_col=0)
    cl.index = cl.index.astype(str)
    cl = cl[["cluster", "cluster_profile", "profile_peak_hour", "miss_share"]]
    out = info.set_index(info.camera_id.astype(str)).join(cl, how="left")
    out["cluster_name"] = out["cluster"].map(CLUSTER_NAMES)
    return out


@st.cache_data(show_spinner=False)
def load_hourly() -> pd.DataFrame:
    df = load_facts()
    h = df.groupby(["camera_id", "date", "hour"], as_index=False).agg(
        mean_vpf=("vpf_union", "mean"), n_frames=("vpf_union", "size"),
        rain_mm=("rain_mm", "first"), n_total=("n_total", "mean"),
        congestion=("congestion_score", "mean"),
        sampling=("sampling_strategy", "first"))
    return h


@st.cache_data(show_spinner=False)
def load_profile() -> pd.DataFrame:
    """Camera x hour mean vpf (NaN where a camera-hour has no frames)."""
    h = load_hourly()
    p = h.pivot_table(index="camera_id", columns="hour", values="mean_vpf")
    return p.reindex(columns=range(6, 21))


def profile_z(p: pd.DataFrame) -> pd.DataFrame:
    z = (p.T - p.mean(axis=1)) / (p.std(axis=1) + 1e-9)
    return z.T


@st.cache_data(show_spinner=False)
def load_dash_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(DATA, name))


@st.cache_data(show_spinner=False)
def load_calendar() -> pd.DataFrame:
    cal = pd.read_csv(os.path.join(DATA, "dash_calendar_week.csv"), encoding="utf-8-sig")
    cal = cal.rename(columns={c: c.strip() for c in cal.columns})
    return cal


def load_external_stats() -> dict:
    import json
    with open(os.path.join(DATA, "dash_external_stats.json")) as fh:
        return json.load(fh)


@st.cache_data(show_spinner=False)
def load_detector_eval() -> dict:
    """Headline detector-eval numbers, merged from the two scored JSONs."""
    import json
    with open(os.path.join(DATA, "detector_eval_summary.json")) as fh:
        s = json.load(fh)
    with open(os.path.join(DATA, "detector_eval_wetcheck.json")) as fh:
        w = json.load(fh)
    import pandas as pd
    key = pd.read_csv(os.path.join(DATA, "eval_key.csv"))
    out = dict(s)
    out["truck_surplus"] = w["truck_surplus"]
    out["truck_boxes_total"] = int(key.m_truck.sum())
    out["wet_labeler_says_dry"] = w["wet_labeler_says_dry_total"]
    return out


@st.cache_data(show_spinner=False)
def load_followups() -> dict:
    """Flattened headline numbers from the follow-up runs (F1 night, F2 vehicle mix)."""
    import json
    with open(os.path.join(DATA, "followup_lowlight_summary.json")) as fh:
        low = json.load(fh)
    with open(os.path.join(DATA, "followup_vehicle_mix_summary.json")) as fh:
        mix = json.load(fh)
    return {
        "zero_det_rate_day_sun": low["zero_det_rate_day_sun"],
        "zero_det_rate_night_sun": low["zero_det_rate_night_sun"],
        "clock_says_night_but_sun_is_up": low["clock_says_night_but_sun_is_up"],
        "mix_citywide_corrected": mix["citywide_share_2wheel_recall_corrected"],
        "mix_citywide_observed": mix["citywide_share_2wheel_as_detected"],
        "mix_per_camera_max": mix["per_camera_share_2wheel_max"],
    }


def frame_caption(f: pd.Series) -> str:
    return (f"{f.ts:%a %d %b %H:%M} · {f.n_total} veh "
            f"(car {f.n_car}/bus {f.n_bus}/truck {f.n_truck}/mc {f.n_motorcycle}) · "
            f"vpf {f.vpf_union:.3f} · rain {f.rain_mm:.1f} mm")

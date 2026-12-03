"""Interaction test: widget changes must propagate to the data, and frame image
paths must exist on disk."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))

import pandas as pd
from streamlit.testing.v1 import AppTest

AT = AppTest.from_file(os.path.abspath("app/main.py"), default_timeout=240)
AT.run()
assert not AT.exception, [str(e.value) for e in AT.exception]


def metrics(at):
    return {m.label: m.value for m in at.metric}


print("sliders:", [s.label for s in AT.slider])
print("select_sliders:", [s.label for s in AT.select_slider])
print("selectboxes:", [s.label for s in AT.selectbox])

hs = [s for s in AT.slider if s.label == "Hour"][0]
hs.set_value(6).run()
assert not AT.exception, [str(e.value) for e in AT.exception]
m6 = metrics(AT)

hs = [s for s in AT.slider if s.label == "Hour"][0]
hs.set_value(17).run()
assert not AT.exception, [str(e.value) for e in AT.exception]
m17 = metrics(AT)

print("06:00:", m6["Mean occupancy"], "veh/frame", m6["Mean vehicles/frame"])
print("17:00:", m17["Mean occupancy"], "veh/frame", m17["Mean vehicles/frame"])
assert m6["Mean occupancy"] != m17["Mean occupancy"], "hour change did not affect data"
print("PASS hour slider propagates to data")

f = pd.read_parquet("data/fact_yolo11m.parquet")
sample = f.image_path.sample(200, random_state=0)
missing = [p for p in sample if not os.path.exists(p)]
print("PASS image paths exist on disk" if not missing else f"FAIL missing {len(missing)}")
assert not missing

for page in ["Pattern Discovery", "Data Quality & Rainfall", "Traffic Explorer"]:
    AT.sidebar.radio[0].set_value(page).run()
    assert not AT.exception, (page, [str(e.value)[:200] for e in AT.exception])
    print(f"PASS renders: {page}")

print("\nINTERACTION TESTS PASSED")

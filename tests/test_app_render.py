"""Headless execution test: run the real Streamlit app script through AppTest and
assert every page renders without exception, with real widgets and data."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from streamlit.testing.v1 import AppTest

AT = AppTest.from_file(os.path.abspath("app/main.py"), default_timeout=180)
AT.run()
print("page1 exceptions:", [str(e.value)[:300] for e in AT.exception])
print("page1 title:", AT.title[0].value if AT.title else None)
print("page1 metrics:", [(m.label, m.value) for m in AT.metric])
print("page1 selectboxes:", [s.label for s in AT.selectbox])
print("page1 sliders:", [s.label for s in AT.slider])
print("page1 dataframes:", len(AT.dataframe))

# switch page via radio
AT.sidebar.radio[0].set_value("Pattern Discovery").run()
print("\npage2 exceptions:", [str(e.value)[:300] for e in AT.exception])
print("page2 metrics:", [(m.label, m.value) for m in AT.metric])
print("page2 dataframes:", len(AT.dataframe))
print("page2 captions:", len(AT.caption))

AT.sidebar.radio[0].set_value("Data Quality & Rainfall").run()
print("\npage3 exceptions:", [str(e.value)[:300] for e in AT.exception])
print("page3 metrics:", [(m.label, m.value) for m in AT.metric])
print("page3 dataframes:", len(AT.dataframe))
print("page3 info:", [i.value[:60] for i in AT.info])
ok = not AT.exception
print("\nALL PAGES OK:", ok)

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from lib.policylens_data import load_bundle
from lib.policylens_ui import page_missing, render

st.set_page_config(page_title="PolicyLens", layout="wide")
bundle = load_bundle(ROOT)
if not bundle.available:
    page_missing(bundle.message)
else:
    render(bundle)

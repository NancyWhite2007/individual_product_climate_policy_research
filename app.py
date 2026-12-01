import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from lib.page_eval import render
from lib.page_rest import page_counterfactual, page_pollutants, page_sources
from lib.panel_data import load_manifest, load_month, load_roster, load_zones
from lib.source import connect, rows

st.set_page_config(page_title="试点评估", layout="wide")


def policy_hits(city: str):
    try:
        con = connect()
    except FileNotFoundError:
        return []
    try:
        return rows(
            con,
            """
            SELECT id AS 文件编号, title AS 标题, region AS 地区, doc_number AS 文号,
                   publication_date AS 发布日期
            FROM documents
            WHERE title LIKE ? OR IFNULL(region, '') LIKE ?
            ORDER BY id
            LIMIT 30
            """,
            (f"%{city}%", f"%{city}%"),
        )
    finally:
        con.close()


month = load_month()
roster = load_roster()
zones = load_zones()
manifest = load_manifest()
version = manifest.get("来源日表", "panel/city_month_air.csv.gz")

pages = {
    "试点评估": lambda: render(month, roster, zones, version, policy_hits),
    "城市反事实": lambda: page_counterfactual(roster),
    "污染物与城市差异": lambda: page_pollutants(month, roster, zones),
    "数据与来源": lambda: page_sources(manifest),
}
choice = st.sidebar.radio("页面", list(pages))
st.sidebar.caption("首页是描述性比较。论文里已经估计的结果在「城市反事实」和「数据与来源」，不随首页筛选重算。")
pages[choice]()

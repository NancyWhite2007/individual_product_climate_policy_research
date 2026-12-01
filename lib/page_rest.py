from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from lib.compare import RULE_SAME_PROVINCE, city_changes, group_change, pair_months
from lib.legacy_pages import page_analysis, page_coding, page_files, page_maintain, page_overview
from lib.panel_data import PILOT_ORDER, load_manifest, load_table, load_weather

PILOT_COLOR = "#0E6B6B"
CONTROL_COLOR = "#7E93A8"


def page_counterfactual(roster):
    st.subheader("城市反事实")
    st.caption("这一页只展示已经算好的合成控制和自身趋势结果。改首页筛选不会重算这些数。")
    fit = load_table("scm_fit.csv")
    weights = load_table("scm_weights.csv")
    path = load_table("scm_path.csv")
    if fit.empty or path.empty:
        st.error("未放置合成控制结果。预期文件：panel/scm_fit.csv、panel/scm_path.csv、panel/scm_weights.csv。")
    else:
        pilots = [name for name in PILOT_ORDER if name in set(path["试点"])]
        columns = st.columns(3)
        city = columns[0].selectbox("试点城市", pilots, key="scm_city")
        pollutant = columns[1].selectbox("污染物", ["NO2", "PM25"], format_func=lambda item: "PM2.5" if item == "PM25" else "NO2", key="scm_pollutant")
        spec = columns[2].selectbox("规格", sorted(path["规格"].unique()), key="scm_spec")
        one = path[(path["试点"] == city) & (path["污染物"] == pollutant) & (path["规格"] == spec)].copy()
        one["年份"] = one["年份"].astype(int)
        long = one.melt("年份", ["试点浓度", "合成浓度"], var_name="序列", value_name="浓度")
        long["序列"] = long["序列"].map({"试点浓度": "实际", "合成浓度": "合成"})
        chart = alt.Chart(long).mark_line(point=True).encode(
            x=alt.X("年份:O", title="年份"),
            y=alt.Y("浓度:Q", title="年均浓度（微克/立方米）"),
            color=alt.Color("序列:N", scale=alt.Scale(domain=["实际", "合成"], range=[PILOT_COLOR, CONTROL_COLOR]), legend=alt.Legend(title=None)),
            tooltip=["年份", "序列", alt.Tooltip("浓度:Q", format=".2f")],
        ).properties(height=320, title=f"{city}的年度实际与合成轨迹")
        st.altair_chart(chart, width="stretch")
        one["差距"] = one["试点浓度"] - one["合成浓度"]
        st.dataframe(one[["年份", "试点浓度", "合成浓度", "差距"]], hide_index=True, width="stretch")
        city_fit = fit[(fit["试点"] == city) & (fit["规格"] == spec)]
        if not city_fit.empty:
            row = city_fit.iloc[0]
            column = "NO2政策前RMSPE" if pollutant == "NO2" else "PM25政策前RMSPE"
            st.write(
                f"政策前拟合只使用 2017–2020 年。{pollutant} 的政策前 RMSPE 为 {float(row[column]):.2f} 微克/立方米。"
                f"可用捐赠城市 {int(row['可用捐赠城市数'])} 座，最大权重城市是 {row['最大权重城市']}。"
            )
        city_weights = weights[(weights["试点"] == city) & (weights["规格"] == spec)].sort_values("权重", ascending=False)
        if not city_weights.empty:
            bar = alt.Chart(city_weights).mark_bar(color=PILOT_COLOR).encode(
                x=alt.X("权重:Q", title="权重"),
                y=alt.Y("捐赠城市:N", sort="-x", title=None),
                tooltip=["捐赠城市", alt.Tooltip("权重:Q", format=".3f")],
            ).properties(height=max(180, 26 * len(city_weights)), title="供体权重")
            st.altair_chart(bar, width="stretch")
        st.caption("权重在 2017–2020 年锁定。2021 年及以后没有进入匹配。这里的轨迹是年度值，不是首页的月度描述性比较。")
    if (load_manifest().get("未放置") and any("placebo" in item for item in load_manifest().get("未放置", []))):
        st.info("组级安慰剂结果未放置。预期文件 panel/placebo.csv，需要估计值、安慰剂分布和真实估计所在位置。不能用首页筛选代替安慰剂。")
    its = load_table("its_city_estimates.csv")
    if not its.empty:
        st.subheader("自身趋势外推")
        st.caption("这是每座试点相对自己政策前趋势的外推，不是合成对照。正值表示实际浓度高于自身趋势，不是相对对照下降。")
        show = its[its["含气象"] == 0][["城市", "污染物", "水平变化", "政策后平均效应", "政策后平均效应p", "规格"]]
        st.dataframe(show, hide_index=True, width="stretch")


def page_pollutants(month, roster, zones):
    st.subheader("污染物与城市差异")
    st.caption("下面是整市试点相对同省非试点的描述性变化，算法与首页相同。它不是粒径分解的正式估计。")
    if month.empty:
        st.error("没有月度空气质量表。")
        return
    pilots = [name for name in PILOT_ORDER if name in set(roster.loc[roster["整市试点"], "标准城市名"])]
    pre = ((2017, 1), (2020, 12))
    post = ((2023, 1), (2024, 12))
    rows = []
    for code, label in (("PM25", "PM2.5"), ("PM10", "PM10"), ("NO2", "NO2"), ("SO2", "SO2"), ("O3", "O3"), ("CO", "CO")):
        if code not in set(month["污染物代码"]):
            continue
        detail, _, unit = pair_months(month, roster, code, pilots, RULE_SAME_PROVINCE, zones)
        changes = city_changes(detail, pre, post)
        summary = group_change(changes)
        rows.append({
            "污染物": label,
            "单位": unit,
            "试点变化": summary["试点变化"],
            "对照变化": summary["对照变化"],
            "变化之差": summary["变化之差"],
            "试点数": summary["试点数"],
            "比较窗口": "2017–2020 对 2023–2024，相同日历月",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    both = month[month["污染物代码"].isin(["PM25", "PM10"])].pivot_table(
        index=["标准城市名", "年", "月"], columns="污染物代码", values="浓度", aggfunc="mean"
    ).dropna()
    pilots_only = both[both.index.get_level_values(0).isin(pilots)]
    if not pilots_only.empty and "PM25" in pilots_only and "PM10" in pilots_only:
        ratio = float((pilots_only["PM25"] / pilots_only["PM10"]).mean())
        st.write(f"12 座整市试点在同时有有效月均的月份里，PM2.5 与 PM10 的比值平均为 {ratio:.2f}。这是描述性比值，不是源解析。")
    else:
        st.info("PM2.5 与 PM10 没有足够的同期有效月，不能计算比值。")
    st.info("2017–2019 年工业烟粉尘排放暴露未放置。预期文件 panel/industry_dust_2017_2019.csv，字段：城市代码、标准城市名、年份、工业烟粉尘、单位、来源。")
    weather = load_weather()
    if weather.empty:
        st.caption("月度气象表未放置。")
    else:
        st.caption(f"月度气象已接入 {weather['标准城市名'].nunique()} 座城市，供覆盖核对，不在本页当作处理效应。")


def page_sources(manifest):
    st.subheader("数据与来源")
    if not manifest:
        st.error("没有 panel/manifest.json。")
    else:
        st.write(f"空气月表 {manifest.get('空气月表行数', 0)} 行，城市 {manifest.get('城市数', 0)} 座，重复键 {manifest.get('重复键', '未知')} 个。")
        st.write(f"整市试点：{'、'.join(manifest.get('整市试点', []))}。同省对照资格 {manifest.get('同省对照城市数', 0)} 座。")
        st.write(manifest.get("月份规则", ""))
        st.write("母城不进入同省非试点对照：大连、青岛、武汉、深圳、广州、重庆、成都、眉山、西安、咸阳、北京、上海。")
        missing = manifest.get("未放置", [])
        if missing:
            st.warning("以下文件还没有放入 panel/，对应结果不会显示，也不会用模拟数代替：\n\n" + "\n".join(f"- {item}" for item in missing))
    st.caption("日度原始文件留在研究目录，用于追溯。这个应用读取 panel 里的月表和已经算好的结果表。")
    st.subheader("政策文本")
    tab_overview, tab_files, tab_coding, tab_analysis, tab_maintain = st.tabs(
        ["研究总览", "政策文件与版本", "条款编码与审核", "研究分析", "数据维护与质检"]
    )
    with tab_overview:
        page_overview()
    with tab_files:
        page_files()
    with tab_coding:
        page_coding()
    with tab_analysis:
        page_analysis()
    with tab_maintain:
        page_maintain()

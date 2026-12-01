from __future__ import annotations

import io

import altair as alt
import pandas as pd
import streamlit as st

from lib.compare import (
    RULE_SAME_PROVINCE,
    RULE_ZONE,
    city_changes,
    group_change,
    pair_months,
    plotted,
    supported_pilots,
)
from lib.panel_data import PILOT_ORDER

PILOT_COLOR = "#0E6B6B"
CONTROL_COLOR = "#7E93A8"
AMBER = "#C4841D"
MONTHS = [f"{year:04d}-{month:02d}" for year in range(2017, 2025) for month in range(1, 13)]


def parse_month(text: str) -> tuple[int, int]:
    year, month = text.split("-")
    return int(year), int(month)


def fill_months(frame: pd.DataFrame, display) -> pd.DataFrame:
    start = pd.Period(f"{display[0][0]}-{display[0][1]:02d}", freq="M")
    end = pd.Period(f"{display[1][0]}-{display[1][1]:02d}", freq="M")
    index = pd.period_range(start, end, freq="M")
    base = pd.DataFrame({"年月": [item.strftime("%Y-%m") for item in index]})
    if frame.empty:
        base["试点均值"] = pd.NA
        base["对照均值"] = pd.NA
        base["纳入试点数"] = 0
        return base
    merged = base.merge(frame[["年月", "试点均值", "对照均值", "纳入试点数"]], on="年月", how="left")
    return merged


def trend_chart(frame: pd.DataFrame, unit: str, title: str, domain: tuple[float, float] | None):
    long = frame.melt("年月", ["试点均值", "对照均值"], var_name="序列", value_name="浓度")
    long["序列"] = long["序列"].map({"试点均值": "试点", "对照均值": "对照"})
    counts = frame[["年月", "纳入试点数"]]
    long = long.merge(counts, on="年月", how="left")
    long["日期"] = pd.to_datetime(long["年月"] + "-01")
    y = alt.Y("浓度:Q", title=f"浓度（{unit}）")
    if domain and domain[0] == domain[0]:
        y = y.scale(domain=list(domain))
    line = alt.Chart(long).mark_line(strokeWidth=2).encode(
        x=alt.X("日期:T", title="月份"),
        y=y,
        color=alt.Color(
            "序列:N",
            scale=alt.Scale(domain=["试点", "对照"], range=[PILOT_COLOR, CONTROL_COLOR]),
            legend=alt.Legend(title=None),
        ),
        tooltip=[
            alt.Tooltip("年月:N", title="月份"),
            alt.Tooltip("序列:N", title="序列"),
            alt.Tooltip("浓度:Q", title=f"浓度（{unit}）", format=".2f"),
            alt.Tooltip("纳入试点数:Q", title="有效城市数"),
        ],
    )
    band = alt.Chart(pd.DataFrame({"开始": [pd.Timestamp("2022-08-01")], "结束": [pd.Timestamp("2022-12-01")]})).mark_rect(opacity=0.18, color="#E7D7B1").encode(
        x="开始:T", x2="结束:T"
    )
    rules = alt.Chart(pd.DataFrame({
        "日期": [pd.Timestamp("2022-08-01"), pd.Timestamp("2023-01-01")],
        "标记": ["2022-08 名单公布", "2023-01 政策后起点"],
    })).mark_rule(strokeDash=[4, 3], color="#8A8175").encode(
        x="日期:T",
        tooltip=[alt.Tooltip("标记:N", title="时间标记")],
    )
    return (band + rules + line).properties(height=360, title=title).interactive()


def finite_domain(frames: list[pd.DataFrame]) -> tuple[float, float] | None:
    values = []
    for frame in frames:
        for column in ("试点均值", "对照均值"):
            if column in frame:
                values.extend(frame[column].dropna().tolist())
    if not values:
        return None
    low = min(values)
    high = max(values)
    pad = (high - low) * 0.08 or 1
    return low - pad, high + pad


def fmt(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "无法计算"
    return f"{value:.2f}"


def city_frame(detail: pd.DataFrame, city: str, display) -> pd.DataFrame:
    part = detail[detail["试点"] == city]
    if part.empty:
        return fill_months(pd.DataFrame(), display)
    renamed = part.rename(columns={"试点浓度": "试点均值", "对照浓度": "对照均值"})
    renamed["年月"] = renamed["年"].map(lambda value: f"{int(value):04d}") + "-" + renamed["月"].map(lambda value: f"{int(value):02d}")
    renamed["纳入试点数"] = (renamed["试点均值"].notna() & renamed["对照均值"].notna()).astype(int)
    return fill_months(renamed, display)


def export_bytes(frame: pd.DataFrame, meta: dict) -> bytes:
    buffer = io.StringIO()
    buffer.write("# " + "；".join(f"{key}={value}" for key, value in meta.items()) + "\n")
    frame.to_csv(buffer, index=False)
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def render(month: pd.DataFrame, roster, zones, version: str, policy_hits):
    st.subheader("试点评估")
    st.caption("这里按当前筛选实时计算描述性比较：后期减前期。它不是论文里已经估计的双重差分或合成控制。")
    if month.empty or roster.empty:
        st.error("没有读到 panel/city_month_air.csv.gz 或 panel/roster.csv。请先运行 scripts/build_month_panel.py。")
        return
    options = month[["污染物代码", "污染物", "单位"]].drop_duplicates().set_index("污染物代码")
    labels = {code: f"{row['污染物']}（{row['单位']}）" for code, row in options.iterrows()}
    default_code = "PM25" if "PM25" in labels else next(iter(labels))
    if "eval_pollutant" not in st.session_state:
        st.session_state["eval_pollutant"] = default_code
        st.session_state["eval_cities"] = [name for name in PILOT_ORDER if name in set(roster.loc[roster["整市试点"], "标准城市名"])]
        st.session_state["eval_rule"] = RULE_SAME_PROVINCE
        st.session_state["eval_display_start"] = "2017-01"
        st.session_state["eval_display_end"] = "2024-12"
        st.session_state["eval_pre_start"] = "2017-01"
        st.session_state["eval_pre_end"] = "2020-12"
        st.session_state["eval_post_start"] = "2023-01"
        st.session_state["eval_post_end"] = "2024-12"
        st.session_state["eval_common"] = False
        st.session_state["eval_city"] = "全部试点"
    if st.button("恢复默认"):
        for key in list(st.session_state):
            if key.startswith("eval_"):
                del st.session_state[key]
        st.rerun()
    pilots = [name for name in PILOT_ORDER if name in set(roster.loc[roster["整市试点"], "标准城市名"])]
    top = st.columns(4)
    pollutant = top[0].selectbox("污染物", list(labels), format_func=lambda code: labels[code], key="eval_pollutant")
    chosen = top[1].multiselect("试点城市", pilots, key="eval_cities")
    rule = top[2].selectbox("主对照规则", [RULE_SAME_PROVINCE, RULE_ZONE], key="eval_rule")
    common = top[3].toggle("固定共同试点样本", key="eval_common")
    st.caption("图上看哪个时段，只决定主图画出的月份。用哪两个时段算变化，只决定下面的变化卡和逐城排序。")
    view = st.columns(4)
    display_start = parse_month(view[0].selectbox("图上开始", MONTHS, key="eval_display_start"))
    display_end = parse_month(view[1].selectbox("图上结束", MONTHS, key="eval_display_end"))
    pre_start = parse_month(view[2].selectbox("比较前期开始", MONTHS, key="eval_pre_start"))
    pre_end = parse_month(view[3].selectbox("比较前期结束", MONTHS, key="eval_pre_end"))
    post_cols = st.columns(4)
    post_start = parse_month(post_cols[0].selectbox("比较后期开始", MONTHS, key="eval_post_start"))
    post_end = parse_month(post_cols[1].selectbox("比较后期结束", MONTHS, key="eval_post_end"))
    unit = labels[pollutant].split("（")[-1].rstrip("）")
    if not chosen:
        st.warning("请至少选择一座整市试点。")
        return
    display = (display_start, display_end)
    pre = (pre_start, pre_end)
    post = (post_start, post_end)
    left_detail, left_notes, _ = pair_months(month, roster, pollutant, chosen, RULE_SAME_PROVINCE, zones)
    right_detail, right_notes, _ = pair_months(month, roster, pollutant, chosen, RULE_ZONE, zones)
    left_changes = city_changes(left_detail, pre, post)
    right_changes = city_changes(right_detail, pre, post)
    common_names = sorted(set(supported_pilots(left_changes)) & set(supported_pilots(right_changes)), key=pilots.index)
    if common and not common_names:
        st.warning("两侧没有共同支持的试点，无法做固定样本比较。")
    active_names = common_names if common and common_names else chosen
    if common and common_names:
        left_detail, left_notes, _ = pair_months(month, roster, pollutant, common_names, RULE_SAME_PROVINCE, zones)
        right_detail, right_notes, _ = pair_months(month, roster, pollutant, common_names, RULE_ZONE, zones)
        left_changes = city_changes(left_detail, pre, post)
        right_changes = city_changes(right_detail, pre, post)
    main_detail = left_detail if rule == RULE_SAME_PROVINCE else right_detail
    main_notes = left_notes if rule == RULE_SAME_PROVINCE else right_notes
    main_changes = left_changes if rule == RULE_SAME_PROVINCE else right_changes
    summary = group_change(main_changes)
    city = st.session_state.get("eval_city", "全部试点")
    if city != "全部试点" and city not in active_names:
        city = "全部试点"
        st.session_state["eval_city"] = city
    series = plotted(main_detail if city == "全部试点" else main_detail[main_detail["试点"] == city], display)
    if city == "全部试点":
        series = fill_months(series, display)
        title = f"{labels[pollutant]}：所选试点及其对照"
    else:
        series = city_frame(main_detail, city, display)
        title = f"{city}：试点与其对照"
    left_series = fill_months(plotted(left_detail, display), display)
    right_series = fill_months(plotted(right_detail, display), display)
    domain = finite_domain([series, left_series, right_series])
    counted = series["纳入试点数"].dropna() if not series.empty else series
    sample_n = int(counted.max()) if len(counted) else 0
    post_cols[2].metric("当前图上最多纳入试点", sample_n)
    post_cols[3].metric("可计算变化的试点", summary["试点数"])
    st.altair_chart(trend_chart(series, unit, title, domain), width="stretch")
    st.caption("浅色竖带是 2022 年 8–12 月过渡期。虚线分别是名单公布月和政策后起点。缺测月份断开，不连线、不补值。两组用同一坐标轴。")
    cards = st.columns(3)
    cards[0].metric("试点变化", fmt(summary["试点变化"]), help="每座试点先按相同日历月计算后期减前期，再对试点等权。")
    cards[1].metric("对照变化", fmt(summary["对照变化"]))
    cards[2].metric("两组变化之差", fmt(summary["变化之差"]), help="试点变化减对照变化。")
    st.caption(
        "变化等于后期减前期。每个日历月先在该窗口内取可用年份的平均，再对有前后配对的日历月等权。"
        "跨省汇总时，每座试点先对自己的对照城市等权，再对试点等权，不按对照城市个数加权。"
        f"当前主规则：{rule}。单位：{unit}。"
    )
    st.subheader("两套对照")
    if zones.empty:
        zone_text = "右图需要 panel/air_policy_zones.csv，字段为标准城市名、分区规则、分区。文件未放置，所以右图不能计算。"
    else:
        zone_text = "右图使用表内分区：同省、有对照资格，且分区与试点相同。"
        rule_names = sorted({item for item in zones["分区规则"].dropna().unique() if str(item).strip()})
        if rule_names:
            zone_text += "分区规则：" + "、".join(rule_names) + "。"
    st.caption(zone_text + (" 固定共同样本已开启，两侧只用两套规则都能算出变化的同一批试点。" if common and common_names else ""))
    side_domain = finite_domain([left_series, right_series])
    left_col, right_col = st.columns(2)
    with left_col:
        st.markdown("**同省非试点**")
        st.altair_chart(trend_chart(left_series, unit, "同省非试点", side_domain), width="stretch")
        show_side(left_changes, left_notes)
    with right_col:
        st.markdown("**同省且治气暴露相近**")
        if zones.empty:
            st.info("无法比较：未放置治气分区表。")
        else:
            st.altair_chart(trend_chart(right_series, unit, "同省且治气暴露相近", side_domain), width="stretch")
            show_side(right_changes, right_notes)
    st.subheader("逐城变化")
    usable = main_changes.dropna(subset=["变化之差"]).sort_values("变化之差")
    if usable.empty:
        st.info("当前窗口下没有城市可以同时算出试点和对照的变化。")
    else:
        bar = alt.Chart(usable).mark_bar(color=PILOT_COLOR).encode(
            x=alt.X("变化之差:Q", title=f"试点变化减对照变化（{unit}）"),
            y=alt.Y("试点:N", sort="-x", title=None),
            color=alt.condition(alt.datum.试点 == city, alt.value(AMBER), alt.value(PILOT_COLOR)),
            tooltip=[
                alt.Tooltip("试点:N", title="试点"),
                alt.Tooltip("变化之差:Q", title="变化之差", format=".2f"),
                alt.Tooltip("试点变化:Q", title="试点变化", format=".2f"),
                alt.Tooltip("对照变化:Q", title="对照变化", format=".2f"),
            ],
        ).properties(height=max(220, 28 * len(usable)))
        st.altair_chart(bar, width="stretch")
    picked = st.selectbox("查看城市", ["全部试点"] + active_names, key="eval_city")
    if picked != "全部试点":
        note = main_notes[main_notes["试点"] == picked]
        status = note.iloc[0]["状态"] if len(note) else ""
        names = note.iloc[0]["对照名单"] if len(note) else ""
        st.markdown(f"### {picked}")
        st.write(f"对照状态：{status}")
        st.write(f"对照城市：{names or '无'}")
        city_detail = main_detail[main_detail["试点"] == picked]
        if not city_detail.empty:
            valid = int(city_detail["试点浓度"].notna().sum())
            missing = int(city_detail["试点浓度"].isna().sum())
            st.write(f"该城在月表中的有效月 {valid} 个，浓度为空的月 {missing} 个。")
        hits = policy_hits(picked)
        if hits:
            st.dataframe(hits, hide_index=True, width="stretch")
        else:
            st.caption("政策库里没有用城市名直接检索到的文件。")
    meta = {
        "污染物": labels[pollutant],
        "单位": unit,
        "城市范围": "、".join(active_names),
        "主对照规则": rule,
        "图上时段": f"{display_start[0]:04d}-{display_start[1]:02d} 至 {display_end[0]:04d}-{display_end[1]:02d}",
        "比较前期": f"{pre_start[0]:04d}-{pre_start[1]:02d} 至 {pre_end[0]:04d}-{pre_end[1]:02d}",
        "比较后期": f"{post_start[0]:04d}-{post_start[1]:02d} 至 {post_end[0]:04d}-{post_end[1]:02d}",
        "共同样本": "是" if common else "否",
        "数据版本": version,
        "当前城市": picked,
    }
    st.download_button("下载当前图的数据", data=export_bytes(series, meta), file_name="pilot-eval-chart.csv", mime="text/csv")
    st.download_button("下载逐城变化", data=export_bytes(main_changes, meta), file_name="pilot-eval-cities.csv", mime="text/csv")
    chart_html = trend_chart(series, unit, title, domain).to_html()
    st.download_button("下载当前图表", data=chart_html.encode("utf-8"), file_name="pilot-eval-chart.html", mime="text/html")


def show_side(changes: pd.DataFrame, notes: pd.DataFrame):
    usable = changes.dropna(subset=["变化之差"]) if not changes.empty else changes
    blocked = notes[notes["状态"] != "已纳入"] if not notes.empty else notes
    st.write(f"纳入试点 {len(usable)} 座。变化之差均值 {fmt(group_change(changes)['变化之差'])}。")
    if not usable.empty:
        st.caption("名单：" + "、".join(usable["试点"].tolist()))
    if not blocked.empty:
        for _, row in blocked.iterrows():
            st.caption(f"{row['试点']}：{row['状态']}")

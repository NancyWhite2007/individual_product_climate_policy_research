"""PolicyLens 的 Streamlit 页面。口径在 policylens_data。"""

from __future__ import annotations

from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import altair as alt
import pandas as pd
import streamlit as st

from lib.policylens_data import (
    CURATED_CASES,
    Bundle,
    chain_table,
    city_split,
    composition,
    denominator_note,
    emphasis_note,
    execution_stage,
    execution_summary,
    family_options,
    find_curated,
    l2_options,
    matrix_frame,
    province_split,
    search_policies,
    tool_table,
)

from lib.policylens_map import atlas_url, china_map, metric_values

PAGES = (
    "区域图谱",
    "地级下钻",
    "地区对比",
    "工具对比",
    "政策响应链",
    "政策检索",
    "落地与效果",
    "数据说明",
)

POLICY_FIELDS = (
    ("issuer", "发文单位"),
    ("document_no", "文号"),
    ("signed_date_text", "签署日期原文"),
    ("published_date_text", "公布日期原文"),
    ("effective_date_text", "施行日期原文"),
    ("scope", "适用范围"),
    ("source_url", "来源"),
    ("attachment_url", "附件"),
)


def _safe_link(url: object, label: str) -> str:
    try:
        url = str(url).strip()
        if urlsplit(url).scheme not in {"https", "http"} or not urlsplit(url).hostname:
            return ""
    except ValueError:
        return ""
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def _hero(bundle: Bundle) -> None:
    style = Path(__file__).with_name("policylens_style.css").read_text(encoding="utf-8")
    st.html("<style>" + style + "</style>")
    n = bundle.national_provincial["level"].eq("国家级").sum()
    p = bundle.national_provincial["level"].eq("省级").sum()
    c = bundle.prefecture["record_status"].eq("policy").sum()
    metrics = ((n, "国家级政策"), (p, "省级政策"), (c, "地级主表"), (len(bundle.execution), "执行证据"))
    stats = "".join(f'<div class="pl-stat"><b>{value:,}</b><span>{label}</span></div>' for value, label in metrics)
    st.html(
        '<div class="pl-top"><div class="pl-brand"><span class="pl-logo" aria-hidden="true">P</span>PolicyLens</div>'
        '<span class="pl-pill">阶段性政策数据</span></div>'
        '<section class="pl-hero"><div><div class="pl-eyebrow">POLICY ANALYTICS</div>'
        '<h1>一张图读懂各地政策侧重</h1><p>看各地把政策重点放在哪，再沿国家、省、市追到实际执行。</p></div>'
        f'<div class="pl-stats">{stats}</div></section>'
    )


def render(bundle: Bundle) -> None:
    _hero(bundle)
    page = st.segmented_control("分析视图", PAGES, default=PAGES[0], selection_mode="single", label_visibility="collapsed") or PAGES[0]
    if bundle.checks:
        st.warning("数据校验与对照快照不一致：" + "；".join(bundle.checks))
    {
        "区域图谱": page_matrix,
        "地级下钻": lambda data: page_matrix(data, drill=True),
        "地区对比": page_compare,
        "工具对比": page_tools,
        "政策响应链": page_chains,
        "政策检索": page_search,
        "落地与效果": page_execution,
        "数据说明": page_about,
    }[page](bundle)
    st.divider()
    st.caption("地级数据为阶段性收录。未收录不等于没有政策；执行记录不计入政策数量。")


def page_missing(message: str) -> None:
    st.title("PolicyLens")
    st.markdown("**比较不同地区如何用不同的政策工具实现同一个目标。**")
    st.warning(message)
    st.markdown(
        "把六份 CSV 按原名放进本目录的 `data/` 后重新打开。"
        "`data_templates/` 只有表头，不能代替这六份表。"
    )
    page_about_static()


def page_matrix(bundle: Bundle, drill: bool = False) -> None:
    st.header("地级下钻" if drill else "区域图谱")
    st.caption("按地区显示政策收录量、主题占比或主题多样性。颜色深浅表示当前指标，不代表政策强度。")
    years = _years(bundle)
    families = family_options(bundle.taxonomy)
    filters = st.container(border=True)
    c1, c2, c3, c4 = filters.columns(4)
    query = st.query_params
    saved_years = [y for y in years if str(y) in query.get_all("py")]
    year_pick = c1.multiselect("年份", years, default=saved_years, placeholder="全部年份")
    family_codes = [""] + [code for code, _ in families]
    family_index = family_codes.index(query.get("pt", "")) if query.get("pt", "") in family_codes else 0
    theme_l1 = c2.selectbox("一级主题", family_codes, index=family_index, format_func=lambda code: "全部一级主题" if code == "" else dict(families)[code])
    themes = l2_options(bundle.taxonomy, theme_l1)
    theme_codes = [""] + [code for code, _ in themes]
    theme_index = theme_codes.index(query.get("ps", "")) if query.get("ps", "") in theme_codes else 0
    theme_l2 = c3.selectbox("二级主题", theme_codes, index=theme_index, format_func=lambda code: "全部二级主题" if code == "" else dict(themes)[code])
    metrics = {"count": "已收录量", "share": "主题占比", "diversity": "二级主题数"}
    saved_metric = query.get("pm", "count")
    metric = c4.selectbox("显示指标", list(metrics), index=list(metrics).index(saved_metric) if saved_metric in metrics else 0, format_func=metrics.get)
    opts = filters.columns(3)
    level = "地级" if drill else opts[0].radio("层级", ["省级", "地级"], index=int(query.get("pd") == "1"), horizontal=True)
    include_partial = opts[1].checkbox("计入局部适用", value=query.get("pp") == "1", key=f"atlas-partial-{drill}")
    include_historical = opts[2].checkbox("显示历史辖区", value=query.get("ph") == "1", key=f"atlas-history-{drill}")
    parent = ""
    if level == "地级":
        provinces = _province_options(bundle)
        parent = filters.selectbox("下钻省份", [code for code, _ in provinces], format_func=lambda code: dict(provinces)[code], index=_index(provinces, query.get("pa", "210000")))
        name = dict(provinces)[parent]
        if name in {"北京市", "天津市", "上海市", "重庆市"}:
            st.info(f"{name}按实际发文层级保留在省级，不虚设地级单位。")
            return
    frame = matrix_frame(
        bundle.policies,
        bundle.regions,
        level=level,
        parent_code=parent,
        include_partial=include_partial,
        include_historical=include_historical,
        years=year_pick or None,
        theme_l1=theme_l1,
        theme_l2=theme_l2,
        metric=metric,
    )
    if frame.empty:
        st.info("当前省份没有可展示的地级辖区。")
        return
    left, right = st.columns([2.15, 1])
    grid = left.container(border=True)
    details = right.container(border=True)
    details.subheader("地区档案")
    choices = dict(zip(frame["代码"], frame["地区"]))
    default = query.get("pa", "440000") if level == "省级" else next(iter(choices))
    chosen_idx = list(choices).index(default) if default in choices else 0
    code = details.selectbox("查看地区", list(choices), index=chosen_idx, format_func=choices.get, key=f"atlas-region-{level}-{parent}")
    state = {
        "py": year_pick, "pt": theme_l1, "ps": theme_l2, "pm": metric,
        "pp": "1" if include_partial else "", "ph": "1" if include_historical else "",
    }
    grid.subheader("地级地区分布" if level == "地级" else "中国政策地图")
    if level == "省级":
        grid.html(china_map(frame, code, state, metrics[metric]))
        with grid.expander("切换到省域卡片"):
            st.html(_region_tiles(frame))
        if code not in {"110000", "120000", "310000", "500000", "710000", "810000", "820000"}:
            href = escape(atlas_url(state, code, drill=True), quote=True)
            details.html(f'<a href="{href}" target="_top">查看本省地级政策 →</a>')
    else:
        grid.html(_region_tiles(frame))
    record = frame[frame["代码"].eq(code)].iloc[0]
    details.metric(choices[code], str(record["展示"]))
    details.caption(str(record["状态"]))
    selected = search_policies(
        bundle.policies, years=year_pick or None,
        province_code=code if level == "省级" else "", prefecture_code=code if level == "地级" else "",
        theme_l1=theme_l1, theme_l2=theme_l2, include_partial=include_partial,
        include_historical=include_historical,
    )
    details.markdown("**相关政策**")
    for _, row in selected.head(5).iterrows():
        link = _safe_link(row["source_url"], str(row["title"]))
        details.html(f'<div>{link or escape(str(row["title"]))}</div>')
    if selected.empty:
        details.caption("当前筛选没有匹配记录。")
    _legend()
    with st.expander("查看分布明细表"):
        st.dataframe(frame.drop(columns=["父省"], errors="ignore"), width="stretch", hide_index=True)


def _region_tiles(frame: pd.DataFrame) -> str:
    nums = metric_values(frame)
    peak = nums.max()
    cards = []
    for i, (_, row) in enumerate(frame.iterrows()):
        value = nums.iloc[i]
        colour = "empty" if pd.isna(value) or value <= 0 else str(min(4, 1 + int(4 * value / peak)))
        title = escape(str(row["地区"]))
        label = escape(str(row["展示"]))
        cards.append(f'<div class="pl-region pl-region-{colour}"><b>{title}</b><span>{label}</span></div>')
    return '<div class="pl-grid">' + "".join(cards) + "</div>"


def page_compare(bundle: Bundle) -> None:
    st.title("地区对比")
    st.caption("省域＝省级发文＋辖区内现行地级发文。地级＝两地本级发文，不复制上级政策。执行记录不计入。")
    mode = st.radio("比较单位", ["省域", "地级"], horizontal=True)
    years = _years(bundle)
    families = family_options(bundle.taxonomy)
    c1, c2, c3 = st.columns(3)
    year_pick = c1.multiselect("同一年度", years, placeholder="全部年度")
    theme_l1 = c2.selectbox("一级主题", [""] + [code for code, _ in families], format_func=lambda code: "全部一级主题" if not code else dict(families)[code], key="cmp-l1")
    themes = l2_options(bundle.taxonomy, theme_l1)
    theme_l2 = c3.selectbox("二级主题", [""] + [code for code, _ in themes], format_func=lambda code: "不固定二级主题" if not code else dict(themes)[code], key="cmp-l2")
    include_partial = st.checkbox("计入局部适用", value=False, key="cmp-partial")
    kwargs = {
        "include_partial": include_partial,
        "include_historical": False,
        "years": year_pick or None,
        "theme_l1": theme_l1,
    }
    if mode == "省域":
        options = _province_options(bundle)
        left_code, right_code = _pair(options, "210000", "320000", "cmp-prov")
        left = province_split(bundle.policies, bundle.regions, left_code, **kwargs)
        right = province_split(bundle.policies, bundle.regions, right_code, **kwargs)
        split = pd.DataFrame(
            [
                {
                    "地区": left["name"],
                    "状态": left["status"],
                    "省级发文": left["provincial_display"],
                    "辖区现行地级发文": left["prefecture_display"],
                    "合计": left["total"] if left["prefecture_display"] != "不适用（不虚设地级）" else left["provincial_display"],
                },
                {
                    "地区": right["name"],
                    "状态": right["status"],
                    "省级发文": right["provincial_display"],
                    "辖区现行地级发文": right["prefecture_display"],
                    "合计": right["total"] if right["prefecture_display"] != "不适用（不虚设地级）" else right["provincial_display"],
                },
            ]
        )
        kind = "province"
    else:
        options = _city_options(bundle, False)
        left_code, right_code = _pair(options, _code_named(bundle, "抚顺市"), _code_named(bundle, "南京市"), "cmp-city")
        left = city_split(bundle.policies, bundle.regions, left_code, **kwargs)
        right = city_split(bundle.policies, bundle.regions, right_code, **kwargs)
        split = pd.DataFrame(
            [
                {"地区": left["name"], "状态": left["status"], "本级发文": left["own_display"]},
                {"地区": right["name"], "状态": right["status"], "本级发文": right["own_display"]},
            ]
        )
        kind = "city"
    if left_code == right_code:
        st.info("当前选择了同一个地区。换一个地区即可比较差异。")
    _comparison_cards(split)
    st.caption(denominator_note(theme_l1, theme_l2))
    table = composition(
        left["policies"],
        right["policies"],
        bundle.policies,
        kind,
        left_code,
        right_code,
        include_partial=include_partial,
        years=year_pick or None,
        theme_l1=theme_l1,
        theme_l2=theme_l2,
        taxonomy=bundle.taxonomy,
    )
    st.info(emphasis_note(table, str(left["name"]), str(right["name"])))
    st.subheader("哪些主题更突出？")
    view = _composition_view(table, str(left["name"]), str(right["name"]))
    _difference_chart(table, str(left["name"]), str(right["name"]))
    with st.expander("查看件数、分母和百分点差"):
        st.dataframe(view, width="stretch", hide_index=True)
    if kind == "city" and {str(left["name"]), str(right["name"])} == {c["city"] for c in CURATED_CASES}:
        st.subheader("同一目标，工具有何不同？")
        _curated_pair(bundle)
    st.caption("百分点差＝左侧份额减右侧份额。份额为 0 只说明当前收录里没有分到该类，不等于当地没有这类政策。")


def page_tools(bundle: Bundle) -> None:
    st.title("工具对比")
    st.caption("同一目标下的工具线索可以并列出现。各项占比来自标题和适用范围，不能相加为 100%，也不是效果排行。")
    options = _city_options(bundle, False)
    left_code, right_code = _pair(options, _code_named(bundle, "抚顺市"), _code_named(bundle, "南京市"), "tool-city")
    years = _years(bundle)
    families = family_options(bundle.taxonomy)
    c1, c2 = st.columns(2)
    year_pick = c1.multiselect("年份", years, placeholder="全部年份", key="tool-year")
    theme_l1 = c2.selectbox("一级主题", [""] + [code for code, _ in families], format_func=lambda code: "全部一级主题" if not code else dict(families)[code], key="tool-l1")
    include_partial = st.checkbox("计入局部适用", value=False, key="tool-partial")
    kwargs = {"include_partial": include_partial, "years": year_pick or None, "theme_l1": theme_l1}
    left = city_split(bundle.policies, bundle.regions, left_code, **kwargs)
    right = city_split(bundle.policies, bundle.regions, right_code, **kwargs)
    view = tool_table(left["policies"]).merge(tool_table(right["policies"]), on="工具线索", suffixes=("（左）", "（右）"))
    view = view.rename(columns={
        "命中（左）": f"{left['name']}命中",
        "分母（左）": f"{left['name']}分母",
        "线索占比（左）": f"{left['name']}占比",
        "命中（右）": f"{right['name']}命中",
        "分母（右）": f"{right['name']}分母",
        "线索占比（右）": f"{right['name']}占比",
        "说明（左）": "说明",
    }).drop(columns=["说明（右）"], errors="ignore")
    for column in view.columns:
        if column.endswith("占比"):
            view[column] = view[column].map(_pct)
    st.dataframe(view, width="stretch", hide_index=True)
    st.caption("某一工具为 0，只表示标题线索没有命中，不能据此断言另一地没有同类工具。")
    st.subheader("人工对照")
    st.caption("示例：抚顺与南京对同一国家行动的不同响应。")
    _curated_pair(bundle)


def _comparison_cards(split: pd.DataFrame) -> None:
    cards = []
    for row in split.to_dict("records"):
        counts = " · ".join(f'{escape(key)} {escape(str(value))}' for key, value in row.items() if key not in {"地区", "状态"})
        cards.append(f'<article class="pl-compare-card"><span class="pl-tag">{escape(str(row["状态"]))}</span>'
                     f'<h3>{escape(str(row["地区"]))}</h3><p>{counts}</p></article>')
    st.html('<div class="pl-contrast">' + "".join(cards) + "</div>")


def _difference_chart(table: pd.DataFrame, left: str, right: str) -> None:
    if table.empty:
        return
    plot = table[["代码", "类别", "百分点差"]].copy()
    plot["百分点差"] = pd.to_numeric(plot["百分点差"], errors="coerce")
    plot = plot.dropna(subset=["百分点差"])
    if plot.empty:
        st.caption("当前没有可比较的占比分母。")
        return
    plot["类别"] = plot["代码"].astype(str) + " " + plot["类别"].astype(str)
    plot["侧重方向"] = plot["百分点差"].map(lambda n: "左侧" if n >= 0 else "右侧")
    plot["差距大小"] = plot["百分点差"].abs()
    order = plot.sort_values("差距大小", ascending=False)["类别"].tolist()
    chart = alt.Chart(plot).mark_bar(cornerRadius=4).encode(
        y=alt.Y("类别:N", sort=order, title=None, axis=alt.Axis(labelLimit=210)),
        x=alt.X("百分点差:Q", title=f"百分点差：{left} − {right}"),
        color=alt.Color("侧重方向:N", scale=alt.Scale(domain=["左侧", "右侧"], range=["#08756e", "#a45921"]), legend=None),
        tooltip=[alt.Tooltip("类别:N"), alt.Tooltip("百分点差:Q", format=".1f")],
    ).properties(height=alt.Step(30))
    st.altair_chart(chart, width="stretch")


def _curated_pair(bundle: Bundle) -> None:
    cards = []
    for case in CURATED_CASES:
        found = find_curated(bundle.policies, case["city"], case["document_no"])
        source = "" if found.empty else _safe_link(found.iloc[0]["source_url"], "打开政策原文")
        cards.append(f'<article class="pl-compare-card"><span class="pl-tag">{escape(case["document_no"])}</span>'
                     f'<h3>{escape(case["city"])}</h3><p>{escape(case["reading"])}</p>{source or "当前快照未附可用原文链接。"}</article>')
    st.html('<div class="pl-contrast">' + "".join(cards) + "</div>")


def page_chains(bundle: Bundle) -> None:
    st.title("政策响应链")
    st.caption("只按已整理的 chain_id 和 step 展示。主题相近不会自动连成承接。执行证据缺失时留空。")
    themes = list(dict.fromkeys(bundle.chains["theme"].tolist()))
    if not themes:
        st.info("当前没有可展示的响应链。")
        return
    home = "大气治理" if "大气治理" in themes else themes[0]
    theme = st.segmented_control("主题", themes, default=home) or home
    subset = bundle.chains[bundle.chains["theme"] == theme]
    chain_ids = list(dict.fromkeys(subset["chain_id"].tolist()))
    labels = {}
    for chain_id in chain_ids:
        province = subset.loc[subset["chain_id"] == chain_id, "province_name"].iloc[0]
        labels[chain_id] = f"{province} · {chain_id}"
    default_chain = "air-320000" if "air-320000" in chain_ids else chain_ids[0]
    chain_id = st.selectbox("分支", chain_ids, index=chain_ids.index(default_chain), format_func=lambda item: labels[item])
    nodes = chain_table(bundle.chains, chain_id)
    cards = []
    for _, node in nodes.iterrows():
        relation = str(node["relation_type"])
        css = {"related_noncausal": "pl-related", "unverified": "pl-pending"}.get(relation, "")
        edge = escape(str(node["连线"]))
        step = escape(str(node["step"]) + " · " + str(node["step_label"]))
        title = escape(str(node["title"]))
        summary = escape(str(node["summary"]).strip() or "暂无可核实材料。")
        evidence = escape(str(node["evidence_label"]).strip() or "暂无")
        source = _safe_link(node["出处"], "打开出处") or "暂未附出处"
        cards.append(f'<article class="pl-node {css}"><div class="pl-edge">{edge}</div>'
                     f'<div class="pl-node-card"><span class="pl-tag">{step}</span><h3>{title}</h3>'
                     f'<p>{summary}</p><p><small>证据：{evidence}</small></p>{source}</div></article>')
    st.html('<div class="pl-chain">' + "".join(cards) + "</div>")
    st.caption("实线：文件明确承接或有正式审批。虚线：同一主题，但不能确认承接。待核：没有足够证据。")
    st.caption("未串成主线的政策仍可到「政策检索」查找，未找到执行证据不等于当地没有执行。")

def page_search(bundle: Bundle) -> None:
    st.title("政策检索")
    st.caption("结果按国家级、省级、地级排列。空着的日期、文号和链接保持空白，不补写。")
    years = _years(bundle)
    families = family_options(bundle.taxonomy)
    c1, c2, c3, c4 = st.columns(4)
    level = c1.selectbox("层级", ["", "国家级", "省级", "地级"], format_func=lambda value: value or "全部层级")
    year_pick = c2.multiselect("年份", years, placeholder="全部年份", key="search-year")
    theme_l1 = c3.selectbox("一级主题", [""] + [code for code, _ in families], format_func=lambda code: "全部" if not code else dict(families)[code], key="search-l1")
    themes = l2_options(bundle.taxonomy, theme_l1)
    theme_l2 = c4.selectbox("二级主题", [""] + [code for code, _ in themes], format_func=lambda code: "全部" if not code else dict(themes)[code], key="search-l2")
    provinces = _province_options(bundle)
    cities = _city_options(bundle, True)
    d1, d2 = st.columns(2)
    province_code = d1.selectbox("省级地区", [""] + [code for code, _ in provinces], format_func=lambda code: "不限" if not code else dict(provinces)[code])
    city_code = d2.selectbox("地级地区", [""] + [code for code, _ in cities], format_func=lambda code: "不限" if not code else dict(cities)[code])
    e1, e2 = st.columns(2)
    title = e1.text_input("题名包含")
    document_no = e2.text_input("文号包含")
    include_partial = st.checkbox("包含局部适用", value=True)
    include_historical = st.checkbox("包含历史辖区", value=False, key="search-hist")
    found = search_policies(
        bundle.policies,
        years=year_pick or None,
        province_code=province_code,
        prefecture_code=city_code,
        theme_l1=theme_l1,
        theme_l2=theme_l2,
        title=title,
        document_no=document_no,
        level=level,
        include_partial=include_partial,
        include_historical=include_historical,
    )
    st.write(f"当前 {len(found)} 条")
    view = _policy_view(found)
    st.dataframe(view, width="stretch", hide_index=True)
    st.download_button("导出当前筛选", view.to_csv(index=False).encode("utf-8-sig"), "policylens_search.csv", "text/csv")
    if found.empty:
        return
    labels = [f"{row.level}｜{row.title}" for row in found.itertuples(index=False)]
    pick = st.selectbox("查看一条", range(len(found)), format_func=lambda i: labels[i])
    row = found.iloc[int(pick)]
    st.subheader(str(row["title"]))
    for key, label in POLICY_FIELDS:
        value = str(row[key]).strip()
        if key == "source_url" and value:
            st.markdown(f"{label}：[{value}]({value})")
        else:
            st.write(f"{label}：{value or '（空）'}")


def page_execution(bundle: Bundle) -> None:
    st.title("落地与效果")
    st.caption("阶段只按执行表的 stage_code 显示。授信不等于实放，园区不等于全市，观测变化不等于政策因果效果。")
    st.info("环境面板和研究设计还没有接入。这一页不给出估计值、显著性和效果排名。")
    work = bundle.execution.copy()
    work["阶段码归类"] = work["stage_code"].map(execution_stage)
    provinces = _province_options(bundle)
    cities = _city_options(bundle, True)
    c1, c2 = st.columns(2)
    province_code = c1.selectbox("省级地区", [""] + [code for code, _ in provinces], format_func=lambda code: "不限" if not code else dict(provinces)[code], key="ex-prov")
    city_code = c2.selectbox("地级地区", [""] + [code for code, _ in cities], format_func=lambda code: "不限" if not code else dict(cities)[code], key="ex-city")
    if province_code:
        work = work[work["province_code"] == province_code]
    if city_code:
        work = work[work["prefecture_code"] == city_code]
    summary = execution_summary(work, bundle.taxonomy)
    st.dataframe(summary, width="stretch", hide_index=True)
    st.caption("条数只统计执行记录，不加进政策件数，也不把标题里的金额加总。")
    unmarked = work[work["阶段码归类"] == "未标阶段"]
    st.write(f"未标阶段 {len(unmarked)} 条。空的 stage_code 留在这里，含糊写法也不并入 D01–D08。")
    if not unmarked.empty:
        st.dataframe(unmarked["stage_code"].value_counts(dropna=False).rename_axis("原文阶段码").reset_index(name="条数"), hide_index=True)
    stage = st.selectbox("查看阶段", ["全部"] + summary["阶段"].tolist())
    if stage == "全部":
        detail = work
    elif stage == "未标阶段":
        detail = work[work["阶段码归类"] == "未标阶段"]
    else:
        label_to_code = dict(zip(summary["阶段"], summary["阶段码"], strict=False))
        detail = work[work["阶段码归类"] == label_to_code.get(stage, "")]
    show = detail[["prefecture_name", "stage_code", "stage_label", "title", "event_date_text", "year", "scope", "source_url"]].rename(columns={
        "prefecture_name": "地区",
        "stage_code": "原文阶段码",
        "stage_label": "原文阶段名",
        "title": "题名",
        "event_date_text": "事件日期原文",
        "year": "年份",
        "scope": "范围描述",
        "source_url": "来源",
    })
    st.dataframe(show, width="stretch", hide_index=True)
    st.download_button("导出当前执行记录", show.to_csv(index=False).encode("utf-8-sig"), "policylens_execution_view.csv", "text/csv")


def page_about(bundle: Bundle) -> None:
    page_about_static()
    st.subheader("分类怎么读")
    cols = st.columns(3)
    for col, (code, label) in zip(cols, family_options(bundle.taxonomy)):
        card = col.container(border=True)
        card.markdown(f"**{code} · {label.removeprefix(code).strip(' ·｜|-')}**")
        for subtype, name in l2_options(bundle.taxonomy, code):
            card.write(f"{subtype} · {name.removeprefix(subtype).strip(' ·｜|-')}")
    st.caption("D01–D08 描述执行阶段，不是第四个政策大类。")
    st.subheader("这次读入的数量")
    np_df = bundle.national_provincial
    pf = bundle.prefecture
    st.markdown(
        f"- 国家与省级 {len(np_df)} 条（国家级 {(np_df['level']=='国家级').sum()}，省级 {(np_df['level']=='省级').sum()}）。\n"
        f"- 地级 {len(pf)} 条（主表 {(pf['record_status']=='policy').sum()}，局部适用 {(pf['record_status']=='partial_scope').sum()}）。\n"
        f"- 执行记录 {len(bundle.execution)} 条。\n"
        f"- 地区表现行地级 {((bundle.regions['level']=='地级') & (bundle.regions['historical']=='0')).sum()} 个，"
        f"历史地级 {((bundle.regions['level']=='地级') & (bundle.regions['historical']=='1')).sum()} 个。\n"
        f"- 响应链 {bundle.chains['chain_id'].nunique()} 条分支、{len(bundle.chains)} 个节点、{bundle.chains['theme'].nunique()} 个主题。"
    )
    if bundle.checks:
        st.error("校验未通过：" + "；".join(bundle.checks))
    else:
        st.success("六张表的行数、A/B/C 主题和 D01–D08 阶段与这次快照一致。覆盖计数仍然不是验收。")


def page_about_static() -> None:
    st.title("数据说明")
    st.markdown(
        """
地级数据是阶段性底稿，随核验更新。这里没有写「全国全量」。未收录不等于当地没有政策。

标题里识别出的工具只是检索线索，不能代替读原文。执行记录说明措施有没有往下走的公开材料，不能单独证明环境改善了多少。

**已经接上的页面：** 地区矩阵、省域和地级对比、工具线索与抚顺／南京人工对照、预设响应链、政策检索和导出、执行阶段浏览。

**还没有做：** 有许可的正式地图、逐条可审计的强度评分、环境质量面板、因果效应估计。
        """
    )


def _legend() -> None:
    st.caption("已收录·待核：快照里有政策，但本导出没有做验收。未收录：快照中没有政策，不画成 0。筛选下无记录：该地区有别的政策，只是没进当前年份或主题。不适用：台港澳不在这批地级采集里；直辖市不虚设地级。历史辖区默认不进入现行比较。")


def _composition_view(table: pd.DataFrame, left: str, right: str) -> pd.DataFrame:
    if table.empty:
        return table
    view = table.copy()
    view[f"{left} n/N"] = view.apply(lambda row: _ratio(row["甲n"], row["甲N"]), axis=1)
    view[f"{right} n/N"] = view.apply(lambda row: _ratio(row["乙n"], row["乙N"]), axis=1)
    view["百分点差"] = view["百分点差"].map(lambda value: "—" if pd.isna(value) else f"{value:.1f}")
    return view[["代码", "类别", f"{left} n/N", f"{right} n/N", "百分点差"]]


def _policy_view(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["层级", "地区", "题名", "文号", "年份", "一级主题", "二级主题"])
    view = pd.DataFrame({
        "层级": frame["level"],
        "地区": frame.apply(lambda row: row["prefecture_name"] or row["province_name"] or "全国", axis=1),
        "题名": frame["title"],
        "发文单位": frame["issuer"],
        "文号": frame["document_no"],
        "年份": frame["year"],
        "一级主题": frame["theme_l1"],
        "二级主题": frame["theme_l2"],
        "签署日期原文": frame["signed_date_text"],
        "公布日期原文": frame["published_date_text"],
        "施行日期原文": frame["effective_date_text"],
        "适用范围": frame["scope"],
        "来源": frame["source_url"],
        "记录类型": frame["record_status"].map({"policy": "主表", "partial_scope": "局部适用"}).fillna(frame["record_status"]),
    })
    return view.reset_index(drop=True)


def _years(bundle: Bundle) -> list[str]:
    values = pd.to_numeric(bundle.policies["year"], errors="coerce").dropna().astype(int)
    return [str(year) for year in sorted(values.unique())]


def _province_options(bundle: Bundle) -> list[tuple[str, str]]:
    frame = bundle.regions[bundle.regions["level"] == "省级"].sort_values("region_code")
    return [(row.region_code, row.region_name) for row in frame.itertuples(index=False)]


def _city_options(bundle: Bundle, include_historical: bool) -> list[tuple[str, str]]:
    frame = bundle.regions[bundle.regions["level"] == "地级"].sort_values("region_code")
    if not include_historical:
        frame = frame[frame["historical"] != "1"]
    return [(row.region_code, f"{row.region_name}（{row.parent_province_name}）") for row in frame.itertuples(index=False)]


def _code_named(bundle: Bundle, name: str) -> str:
    hit = bundle.regions[bundle.regions["region_name"] == name]
    if hit.empty:
        return ""
    return str(hit.iloc[0]["region_code"])


def _pair(options: list[tuple[str, str]], left_default: str, right_default: str, key: str) -> tuple[str, str]:
    codes = [code for code, _ in options]
    labels = dict(options)
    c1, c2 = st.columns(2)
    left = c1.selectbox("左侧", codes, index=_index(options, left_default), format_func=lambda code: labels[code], key=f"{key}-l")
    right = c2.selectbox("右侧", codes, index=_index(options, right_default), format_func=lambda code: labels[code], key=f"{key}-r")
    return left, right


def _index(options: list[tuple[str, str]], code: str) -> int:
    codes = [item[0] for item in options]
    return codes.index(code) if code in codes else 0


def _pct(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def _ratio(numerator: object, denominator: object) -> str:
    if denominator in (0, "0") or pd.isna(denominator):
        return "—"
    return f"{int(numerator)}/{int(denominator)}"

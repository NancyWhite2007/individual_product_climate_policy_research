"""PolicyLens 的 Streamlit 页面。口径在 policylens_data。"""

from __future__ import annotations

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

PAGES = (
    "区域图谱",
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


def render(bundle: Bundle) -> None:
    st.sidebar.title("PolicyLens")
    st.sidebar.caption("比较同一目标下各地用了什么政策工具，以及记录推进到了哪一步。")
    page = st.sidebar.radio("页面", PAGES)
    _sidebar_note()
    if bundle.checks:
        st.sidebar.warning("数据校验与对照快照不一致：" + "；".join(bundle.checks))
    {
        "区域图谱": page_matrix,
        "地区对比": page_compare,
        "工具对比": page_tools,
        "政策响应链": page_chains,
        "政策检索": page_search,
        "落地与效果": page_execution,
        "数据说明": page_about,
    }[page](bundle)


def page_missing(message: str) -> None:
    st.title("PolicyLens")
    st.markdown("**比较不同地区如何用不同的政策工具实现同一个目标。**")
    st.warning(message)
    st.markdown(
        "把六份 CSV 按原名放进本目录的 `data/` 后重新打开。"
        "公开仓库里的 `data_templates/` 只有表头，不是政策样本。"
    )
    page_about_static()


def page_matrix(bundle: Bundle) -> None:
    st.title("区域图谱")
    st.caption("没有已确认许可和公开展示条件的底图，这里用可下钻的地区矩阵。格子里的字是收录状态，不是强度排名。")
    years = _years(bundle)
    families = family_options(bundle.taxonomy)
    c1, c2, c3, c4 = st.columns(4)
    year_pick = c1.multiselect("年份", years, placeholder="全部年份")
    theme_l1 = c2.selectbox("一级主题", [""] + [code for code, _ in families], format_func=lambda code: "全部一级主题" if code == "" else dict(families)[code])
    themes = l2_options(bundle.taxonomy, theme_l1)
    theme_l2 = c3.selectbox("二级主题", [""] + [code for code, _ in themes], format_func=lambda code: "全部二级主题" if code == "" else dict(themes)[code])
    metric = c4.selectbox("格子内容", ["count", "share", "diversity"], format_func=lambda key: {"count": "已收录量", "share": "主题占比", "diversity": "二级主题数"}[key])
    level = st.radio("层级", ["省级", "地级"], horizontal=True)
    include_partial = st.checkbox("计入局部适用", value=False)
    include_historical = st.checkbox("显示历史辖区", value=False)
    parent = ""
    if level == "地级":
        provinces = _province_options(bundle)
        parent = st.selectbox("下钻省份", [code for code, _ in provinces], format_func=lambda code: dict(provinces)[code], index=_index(provinces, "210000"))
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
    st.dataframe(_with_bar(frame), width="stretch", hide_index=True)
    _legend()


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
    st.dataframe(split, width="stretch", hide_index=True)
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
    st.dataframe(_composition_view(table, str(left["name"]), str(right["name"])), width="stretch", hide_index=True)
    st.info(emphasis_note(table, str(left["name"]), str(right["name"])))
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
    st.markdown("默认例子是抚顺和南京对国家空气质量改善行动的响应。比较的是写进文件的工具，不是治理效果排名。")
    _curated_case(bundle, CURATED_CASES[0])
    _curated_case(bundle, CURATED_CASES[1])


def page_chains(bundle: Bundle) -> None:
    st.title("政策响应链")
    st.caption("只按已整理的 chain_id 和 step 展示。主题相近不会自动连成承接。执行证据缺失时留空。")
    themes = list(dict.fromkeys(bundle.chains["theme"].tolist()))
    theme = st.selectbox("主题", themes, index=themes.index("大气治理") if "大气治理" in themes else 0)
    subset = bundle.chains[bundle.chains["theme"] == theme]
    chain_ids = list(dict.fromkeys(subset["chain_id"].tolist()))
    labels = {}
    for chain_id in chain_ids:
        province = subset.loc[subset["chain_id"] == chain_id, "province_name"].iloc[0]
        labels[chain_id] = f"{province} · {chain_id}"
    default_chain = "air-320000" if "air-320000" in chain_ids else chain_ids[0]
    chain_id = st.selectbox("分支", chain_ids, index=chain_ids.index(default_chain), format_func=lambda item: labels[item])
    nodes = chain_table(bundle.chains, chain_id)
    for _, node in nodes.iterrows():
        relation = str(node["relation_type"])
        if relation == "explicit_or_approval":
            st.markdown("━━ 实线")
        elif relation == "related_noncausal":
            st.markdown("┈┈ 虚线")
        elif relation == "unverified":
            st.markdown("┈┈ 待核")
        st.markdown(f"**{node['step']} {node['step_label']}**　{node['title']}")
        st.write(node["summary"] if str(node["summary"]).strip() else "（空）")
        evidence = str(node["evidence_label"]).strip()
        source = str(node["出处"]).strip()
        st.caption(f"{node['连线']}　证据标签：{evidence or '（空）'}")
        if source:
            st.markdown(f"[打开出处]({source})")
        else:
            st.caption("出处留空。留空不等于当地没有实施。")
    st.caption("未能出现在这条链上的政策，仍可在「政策检索」里按题名和文号查找。")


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


def _sidebar_note() -> None:
    st.sidebar.caption("阶段性收录，不是全国全量验收。未收录不等于没有政策。执行记录单独成表。")


def _legend() -> None:
    st.caption("已收录·待核：快照里有政策，但本导出没有做验收。未收录：快照中没有政策，不画成 0。筛选下无记录：该地区有别的政策，只是没进当前年份或主题。不适用：台港澳不在这批地级采集里；直辖市不虚设地级。历史辖区默认不进入现行比较。")


def _with_bar(frame: pd.DataFrame) -> pd.DataFrame:
    view = frame.drop(columns=["父省"], errors="ignore").copy()
    numeric = pd.to_numeric(view["展示"], errors="coerce")
    maximum = numeric.max()
    if pd.notna(maximum) and maximum > 0:
        view["条形"] = numeric.map(lambda value: "" if pd.isna(value) else "█" * max(1, int(round(12 * value / maximum))))
    return view


def _composition_view(table: pd.DataFrame, left: str, right: str) -> pd.DataFrame:
    if table.empty:
        return table
    view = table.copy()
    view[f"{left} n/N"] = view.apply(lambda row: _ratio(row["甲n"], row["甲N"]), axis=1)
    view[f"{right} n/N"] = view.apply(lambda row: _ratio(row["乙n"], row["乙N"]), axis=1)
    view["百分点差"] = view["百分点差"].map(lambda value: "—" if pd.isna(value) else f"{value:.1f}")
    return view[["代码", "类别", f"{left} n/N", f"{right} n/N", "百分点差"]]


def _curated_case(bundle: Bundle, case: dict[str, str]) -> None:
    found = find_curated(bundle.policies, case["city"], case["document_no"])
    st.markdown(f"**{case['city']} · {case['document_no']}**")
    st.write(case["reading"])
    if found.empty:
        st.warning("当前数据里没有这份文号。")
        return
    row = found.iloc[0]
    st.write(str(row["title"]))
    scope = str(row["scope"]).strip()
    st.write(f"适用范围：{scope or '（空）'}")
    url = str(row["source_url"]).strip()
    if url:
        st.markdown(f"[打开原文]({url})")
    else:
        st.caption("来源链接：（空）")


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

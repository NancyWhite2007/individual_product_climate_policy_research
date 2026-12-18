"""PolicyLens 数据加载、校验和口径。

政策文件与执行记录分表。D 码只表示执行阶段，不是第四个政策主题。
标题工具规则是多标签线索，各项占比不能加总为 100%。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DATA_FILES = (
    "policylens_national_provincial.csv",
    "policylens_prefecture.csv",
    "policylens_execution.csv",
    "policylens_regions.csv",
    "policylens_taxonomy.csv",
    "policylens_response_chains.csv",
)

POLICY_LEVELS = ("国家级", "省级", "地级")
MAIN_STATUS = "policy"
PARTIAL_STATUS = "partial_scope"
POLICY_FAMILIES = ("A", "B", "C")
EXECUTION_FAMILY = "D"
CANONICAL_STAGES = tuple(f"D0{i}" for i in range(1, 9))
MUNICIPALITIES = ("北京市", "天津市", "上海市", "重庆市")
OUTSIDE_COLLECTION = ("台湾省", "香港特别行政区", "澳门特别行政区")
UNMARKED_STAGE = "未标阶段"
MIN_FOR_EMPHASIS = 5

TOOL_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("财政奖补", ("奖补", "补贴", "奖励资金", "以奖代补", "财政奖励", "补助")),
    ("信贷和风险分担", ("贷款", "信贷", "授信", "贴息", "担保", "风险补偿", "风险分担", "绿色金融", "气候贷")),
    ("排放标准", ("排放标准", "超低排放", "排放限值", "浓度限值")),
    ("约束", ("约束", "限产", "错峰", "淘汰", "禁燃", "严禁", "管控")),
    ("技术改造", ("技术改造", "技改", "锅炉整治", "清洁取暖", "改造")),
    ("交易机制", ("碳交易", "碳市场", "排污权", "碳票", "用能权", "绿证")),
)

CURATED_CASES = (
    {
        "city": "抚顺市",
        "document_no": "抚政办规〔2025〕3号",
        "reading": "抚顺方案侧重燃煤锅炉整治和清洁取暖。",
    },
    {
        "city": "南京市",
        "document_no": "宁政发〔2024〕80号",
        "reading": "南京方案为清洁运输和港口岸电设定了具体目标。",
    },
)

EXPECTED = {
    "np_rows": 474,
    "national": 100,
    "provincial": 374,
    "pf_rows": 3573,
    "pf_policy": 2912,
    "pf_partial": 661,
    "ex_rows": 5314,
    "pref_current": 333,
    "pref_historical": 6,
    "chain_themes": 5,
    "chains": 9,
    "nodes": 36,
}


@dataclass
class Bundle:
    available: bool
    message: str
    national_provincial: pd.DataFrame = field(default_factory=pd.DataFrame)
    prefecture: pd.DataFrame = field(default_factory=pd.DataFrame)
    execution: pd.DataFrame = field(default_factory=pd.DataFrame)
    regions: pd.DataFrame = field(default_factory=pd.DataFrame)
    taxonomy: pd.DataFrame = field(default_factory=pd.DataFrame)
    chains: pd.DataFrame = field(default_factory=pd.DataFrame)
    checks: list[str] = field(default_factory=list)

    @property
    def policies(self) -> pd.DataFrame:
        if self.national_provincial.empty and self.prefecture.empty:
            return pd.DataFrame()
        return pd.concat([self.national_provincial, self.prefecture], ignore_index=True)


def data_dir(root: Path | None = None) -> Path:
    if root is None:
        root = Path(__file__).resolve().parents[1]
    return root / "data"


def load_table(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    for column in frame.columns:
        if column.endswith("_code") or column in {"parent_province_code", "region_code"}:
            frame[column] = frame[column].map(_as_code)
    return frame


def load_bundle(root: Path | None = None) -> Bundle:
    folder = data_dir(root)
    missing = [name for name in DATA_FILES if not (folder / name).exists()]
    if missing:
        return Bundle(
            available=False,
            message=(
                "本地 data/ 还没有政策表："
                + "、".join(missing)
                + "。仓库 data/ 里应有这六份 CSV，缺了就无法做地区比较。"
            ),
        )
    try:
        bundle = Bundle(
            available=True,
            message="",
            national_provincial=load_table(folder / DATA_FILES[0]),
            prefecture=load_table(folder / DATA_FILES[1]),
            execution=load_table(folder / DATA_FILES[2]),
            regions=load_table(folder / DATA_FILES[3]),
            taxonomy=load_table(folder / DATA_FILES[4]),
            chains=load_table(folder / DATA_FILES[5]),
        )
    except Exception as exc:  # noqa: BLE001 — surface a readable load error
        return Bundle(available=False, message=f"读取 CSV 失败：{exc}")
    bundle.checks = validate_bundle(bundle)
    return bundle


def validate_bundle(bundle: Bundle) -> list[str]:
    notes: list[str] = []
    np_df = bundle.national_provincial
    pf = bundle.prefecture
    ex = bundle.execution
    regions = bundle.regions
    taxonomy = bundle.taxonomy
    chains = bundle.chains

    def expect(label: str, got: int, target: int) -> None:
        if got != target:
            notes.append(f"{label}为 {got}，对照快照应为 {target}")

    expect("国家与省级记录", len(np_df), EXPECTED["np_rows"])
    expect("国家级", int((np_df["level"] == "国家级").sum()), EXPECTED["national"])
    expect("省级", int((np_df["level"] == "省级").sum()), EXPECTED["provincial"])
    expect("地级记录", len(pf), EXPECTED["pf_rows"])
    expect("地级主表", int((pf["record_status"] == MAIN_STATUS).sum()), EXPECTED["pf_policy"])
    expect("局部适用", int((pf["record_status"] == PARTIAL_STATUS).sum()), EXPECTED["pf_partial"])
    expect("执行记录", len(ex), EXPECTED["ex_rows"])
    current = (regions["level"] == "地级") & (regions["historical"] == "0")
    historical = (regions["level"] == "地级") & (regions["historical"] == "1")
    expect("现行地级单位", int(current.sum()), EXPECTED["pref_current"])
    expect("历史地级单位", int(historical.sum()), EXPECTED["pref_historical"])
    expect("响应链主题", int(chains["theme"].nunique()), EXPECTED["chain_themes"])
    expect("响应链分支", int(chains["chain_id"].nunique()), EXPECTED["chains"])
    expect("响应链节点", len(chains), EXPECTED["nodes"])

    policy_codes = set(taxonomy.loc[taxonomy["record_type"] == "policy_theme", "family_code"])
    stage_codes = set(taxonomy.loc[taxonomy["record_type"] == "execution_stage", "code"])
    if policy_codes != set(POLICY_FAMILIES):
        notes.append("政策主题家族应为 A/B/C")
    if EXECUTION_FAMILY in policy_codes:
        notes.append("D 被写成了政策主题")
    if stage_codes != set(CANONICAL_STAGES):
        notes.append("执行阶段应为 D01–D08")
    for family, count in (("A", 5), ("B", 5), ("C", 8)):
        got = int(((taxonomy["family_code"] == family) & (taxonomy["record_type"] == "policy_theme")).sum())
        if got != count:
            notes.append(f"{family} 的二级主题应为 {count} 个，现为 {got}")

    policy_themes = set(pd.concat([np_df["theme_l1"], pf["theme_l1"]], ignore_index=True))
    policy_themes.discard("")
    if not policy_themes <= set(POLICY_FAMILIES):
        notes.append("政策表出现了 A/B/C 以外的一级主题：" + "、".join(sorted(policy_themes - set(POLICY_FAMILIES))))
    overlap = set(ex["evidence_id"]) & set(pd.concat([np_df["policy_id"], pf["policy_id"]], ignore_index=True))
    if overlap:
        notes.append(f"执行记录与政策编号重叠 {len(overlap)} 条")
    if regions["acceptance_status"].eq("accepted").any():
        notes.append("地区表出现了已验收标记，但本导出不应把覆盖计数当成验收")
    return notes


def _as_code(value: object) -> str:
    text = "" if value is None else str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text


def _clean(series: pd.Series) -> pd.Series:
    return (
        series.fillna("")
        .astype(str)
        .str.strip()
        .str.replace(" ", "", regex=False)
        .str.replace("　", "", regex=False)
        .str.replace("[", "〔", regex=False)
        .str.replace("]", "〕", regex=False)
        .str.replace("【", "〔", regex=False)
        .str.replace("】", "〕", regex=False)
    )


def dedup_policies(frame: pd.DataFrame) -> pd.DataFrame:
    """按层级、区划、规范化文号和题名去重。无文号时改用题名加日期。不同修订题名不合并。"""
    if frame.empty:
        return frame.copy()
    work = frame.copy()
    level = work["level"].fillna("")
    region = work["prefecture_code"].fillna("")
    region = region.where(level != "省级", work["province_code"].fillna(""))
    region = region.where(level != "国家级", "000000")
    document_no = _clean(work["document_no"])
    title = _clean(work["title"])
    dates = (
        _clean(work["signed_date_text"])
        + "|"
        + _clean(work["published_date_text"])
        + "|"
        + _clean(work["effective_date_text"])
    )
    with_number = level + "|" + region + "|" + document_no + "|" + title
    without_number = level + "|" + region + "|" + title + "|" + dates
    work["_dedup"] = with_number.where(document_no != "", without_number)
    return work.drop_duplicates("_dedup").drop(columns="_dedup")


def policy_universe(
    policies: pd.DataFrame,
    *,
    include_partial: bool = False,
    include_historical: bool = False,
    years: list[str] | None = None,
    theme_l1: str = "",
) -> pd.DataFrame:
    frame = dedup_policies(policies)
    allowed = {MAIN_STATUS, PARTIAL_STATUS} if include_partial else {MAIN_STATUS}
    frame = frame[frame["record_status"].isin(allowed)]
    if not include_historical:
        frame = frame[frame["historical"].fillna("0") != "1"]
    if years:
        frame = frame[frame["year"].isin(years)]
    if theme_l1:
        frame = frame[frame["theme_l1"] == theme_l1]
    return frame.copy()


def _matches_l2(frame: pd.DataFrame, theme_l2: str) -> pd.Series:
    primary = frame["theme_l2"].fillna("") == theme_l2
    tags = frame["tags_l2"].fillna("").map(lambda text: theme_l2 in {part.strip() for part in str(text).split(";") if part.strip()})
    return primary | tags


def place_slice(frame: pd.DataFrame, kind: str, code: str) -> pd.DataFrame:
    if kind == "province":
        provincial = frame[(frame["level"] == "省级") & (frame["province_code"] == code)]
        prefecture = frame[(frame["level"] == "地级") & (frame["province_code"] == code)]
        return pd.concat([provincial, prefecture], ignore_index=True)
    return frame[(frame["level"] == "地级") & (frame["prefecture_code"] == code)].copy()


def coverage_status(row: pd.Series) -> str:
    name = str(row.get("region_name", ""))
    if name in OUTSIDE_COLLECTION:
        return "不适用"
    if str(row.get("historical", "")) == "1":
        return "历史辖区"
    snapshot = str(row.get("snapshot_status", ""))
    if snapshot == "no_policy_in_snapshot":
        return "未收录"
    if snapshot == "province_reference":
        return "省级参照"
    if snapshot == "has_snapshot_policy":
        return "已收录·待核"
    return "待核"


def _count_display(status: str, filtered: int, unfiltered: int, *, municipality_prefecture: bool = False) -> str:
    if municipality_prefecture:
        return "不适用（不虚设地级）"
    if status in {"不适用", "未收录", "历史辖区"}:
        return status
    if filtered == 0 and unfiltered == 0 and status != "省级参照":
        return "未收录"
    if filtered == 0:
        return "筛选下无记录"
    return str(filtered)


def province_split(
    policies: pd.DataFrame,
    regions: pd.DataFrame,
    province_code: str,
    *,
    include_partial: bool = False,
    include_historical: bool = False,
    years: list[str] | None = None,
    theme_l1: str = "",
) -> dict[str, object]:
    region = regions[(regions["level"] == "省级") & (regions["region_code"] == province_code)]
    name = str(region.iloc[0]["region_name"]) if len(region) else province_code
    status = coverage_status(region.iloc[0]) if len(region) else "待核"
    selected = policy_universe(
        policies,
        include_partial=include_partial,
        include_historical=include_historical,
        years=years,
        theme_l1=theme_l1,
    )
    base = policy_universe(
        policies,
        include_partial=include_partial,
        include_historical=include_historical,
    )
    chosen = place_slice(selected, "province", province_code)
    base_place = place_slice(base, "province", province_code)
    provincial = chosen[chosen["level"] == "省级"]
    prefecture = chosen[chosen["level"] == "地级"]
    base_prov = base_place[base_place["level"] == "省级"]
    base_pref = base_place[base_place["level"] == "地级"]
    municipality = name in MUNICIPALITIES
    return {
        "code": province_code,
        "name": name,
        "status": status,
        "provincial": int(len(provincial)),
        "prefecture": 0 if municipality else int(len(prefecture)),
        "provincial_display": _count_display(status, len(provincial), len(base_prov)),
        "prefecture_display": _count_display(
            status,
            0 if municipality else len(prefecture),
            0 if municipality else len(base_pref),
            municipality_prefecture=municipality,
        ),
        "total": int(len(provincial) if municipality else len(chosen)),
        "policies": chosen,
    }


def city_split(
    policies: pd.DataFrame,
    regions: pd.DataFrame,
    prefecture_code: str,
    *,
    include_partial: bool = False,
    include_historical: bool = False,
    years: list[str] | None = None,
    theme_l1: str = "",
) -> dict[str, object]:
    region = regions[(regions["level"] == "地级") & (regions["region_code"] == prefecture_code)]
    name = str(region.iloc[0]["region_name"]) if len(region) else prefecture_code
    status = coverage_status(region.iloc[0]) if len(region) else "待核"
    selected = policy_universe(
        policies,
        include_partial=include_partial,
        include_historical=include_historical,
        years=years,
        theme_l1=theme_l1,
    )
    base = policy_universe(policies, include_partial=include_partial, include_historical=include_historical)
    chosen = place_slice(selected, "city", prefecture_code)
    base_place = place_slice(base, "city", prefecture_code)
    return {
        "code": prefecture_code,
        "name": name,
        "status": status,
        "own": int(len(chosen)),
        "own_display": _count_display(status, len(chosen), len(base_place)),
        "policies": chosen,
    }


def composition(
    left: pd.DataFrame,
    right: pd.DataFrame,
    policies: pd.DataFrame,
    kind: str,
    left_code: str,
    right_code: str,
    *,
    include_partial: bool = False,
    include_historical: bool = False,
    years: list[str] | None = None,
    theme_l1: str = "",
    theme_l2: str = "",
    taxonomy: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """n/N。固定二级主题时，分母是同一筛选下不限该二级主题的入选文件。"""
    labels = {}
    if taxonomy is not None and not taxonomy.empty:
        labels = dict(zip(taxonomy["code"], taxonomy["label"], strict=False))
        for family, group in taxonomy.groupby("family_code"):
            labels[str(family)] = str(group.iloc[0]["family_label"])
    denominator_source = policy_universe(
        policies,
        include_partial=include_partial,
        include_historical=include_historical,
        years=years,
        theme_l1="" if theme_l2 else theme_l1,
    )
    left_den = place_slice(denominator_source, kind, left_code)
    right_den = place_slice(denominator_source, kind, right_code)
    n_left = len(left_den)
    n_right = len(right_den)

    if theme_l2:
        codes = [theme_l2]
    elif theme_l1 and taxonomy is not None and not taxonomy.empty:
        family = taxonomy[(taxonomy["family_code"] == theme_l1) & (taxonomy["record_type"] == "policy_theme")]
        codes = family["code"].tolist()
    elif theme_l1:
        codes = sorted(code for code in set(left["theme_l2"]).union(right["theme_l2"]) if code)
    else:
        codes = list(POLICY_FAMILIES)

    rows = []
    for code in codes:
        if theme_l2:
            hit_left_mask = _matches_l2(left_den, code)
            hit_right_mask = _matches_l2(right_den, code)
            if theme_l1:
                hit_left_mask = hit_left_mask & (left_den["theme_l1"] == theme_l1)
                hit_right_mask = hit_right_mask & (right_den["theme_l1"] == theme_l1)
            hit_left = int(hit_left_mask.sum())
            hit_right = int(hit_right_mask.sum())
        elif theme_l1:
            hit_left = int((left_den["theme_l2"] == code).sum())
            hit_right = int((right_den["theme_l2"] == code).sum())
        else:
            hit_left = int((left_den["theme_l1"] == code).sum())
            hit_right = int((right_den["theme_l1"] == code).sum())
        rows.append(
            {
                "代码": code,
                "类别": labels.get(code, code),
                "甲n": hit_left,
                "甲N": n_left,
                "乙n": hit_right,
                "乙N": n_right,
                "甲份额": _share(hit_left, n_left),
                "乙份额": _share(hit_right, n_right),
                "百分点差": _pp(hit_left, n_left, hit_right, n_right),
            }
        )
    return pd.DataFrame(rows)


def emphasis_note(table: pd.DataFrame, left_name: str, right_name: str) -> str:
    if table.empty:
        return "当前筛选没有可比较的主题。"
    n_left = int(table.iloc[0]["甲N"])
    n_right = int(table.iloc[0]["乙N"])
    if n_left < MIN_FOR_EMPHASIS or n_right < MIN_FOR_EMPHASIS:
        return f"至少一地入选少于 {MIN_FOR_EMPHASIS} 条（{left_name} {n_left}，{right_name} {n_right}），不自动概括哪一边更侧重。"
    ranked = table.dropna(subset=["百分点差"]).copy()
    if ranked.empty:
        return "两侧都有入选文件，但没有可计算的份额差。"
    ranked["绝对差"] = ranked["百分点差"].abs()
    top = ranked.sort_values(["绝对差", "代码"], ascending=[False, True]).iloc[0]
    direction = left_name if top["百分点差"] > 0 else right_name
    if top["百分点差"] == 0:
        direction = "两侧相同"
    return (
        f"两侧入选都不少于 {MIN_FOR_EMPHASIS} 条。收录份额差最大的是「{top['类别']}」："
        f"{left_name} {int(top['甲n'])}/{int(top['甲N'])}，{right_name} {int(top['乙n'])}/{int(top['乙N'])}，"
        f"相差 {top['百分点差']:.1f} 个百分点（差为正表示 {left_name} 更高；这里较高的一侧是{direction}）。"
        "这是收录结构，不是治理效果。"
    )


def denominator_note(theme_l1: str, theme_l2: str) -> str:
    if theme_l2:
        extra = "分子仍只计所选一级主题。" if theme_l1 else ""
        return "已固定二级主题。分母是各地所选年度的全部入选政策，不是这一二级主题自身的条数。" + extra
    if theme_l1:
        return "分母是各地在所选年度、这一级主题下的入选政策。二级主题按主分类 theme_l2 计，附加 tags_l2 不重复加进分母。"
    return "分母是各地在所选年度的全部入选政策。每一侧用自己的入选数，不把两侧合并成一个分母。"


def matrix_frame(
    policies: pd.DataFrame,
    regions: pd.DataFrame,
    *,
    level: str,
    parent_code: str = "",
    include_partial: bool = False,
    include_historical: bool = False,
    years: list[str] | None = None,
    theme_l1: str = "",
    theme_l2: str = "",
    metric: str = "count",
) -> pd.DataFrame:
    selected = policy_universe(
        policies,
        include_partial=include_partial,
        include_historical=include_historical,
        years=years,
        theme_l1=theme_l1,
    )
    if level == "地级":
        pool = regions[regions["level"] == "地级"].copy()
        if parent_code:
            pool = pool[pool["parent_province_code"] == parent_code]
        if not include_historical:
            pool = pool[pool["historical"] != "1"]
    else:
        pool = regions[regions["level"] == "省级"].copy()

    rows = []
    for _, region in pool.sort_values("region_code").iterrows():
        status = coverage_status(region)
        code = str(region["region_code"])
        if level == "地级":
            chosen = place_slice(selected, "city", code)
        else:
            chosen = place_slice(selected, "province", code)
            if str(region["region_name"]) in MUNICIPALITIES:
                chosen = chosen[chosen["level"] == "省级"]
        if theme_l2:
            chosen = chosen[_matches_l2(chosen, theme_l2)]
        count = int(len(chosen))
        diversity = int(chosen["theme_l2"].replace("", pd.NA).nunique(dropna=True)) if count else 0
        denominator = place_slice(
            policy_universe(
                policies,
                include_partial=include_partial,
                include_historical=include_historical,
                years=years,
            ),
            "city" if level == "地级" else "province",
            code,
        )
        if level != "地级" and str(region["region_name"]) in MUNICIPALITIES:
            denominator = denominator[denominator["level"] == "省级"]
        share_n = count
        share_d = int(len(denominator))
        rows.append(
            {
                "代码": code,
                "地区": region["region_name"],
                "状态": status,
                "收录量": count,
                "展示": _matrix_display(
                    status,
                    count,
                    diversity,
                    share_n,
                    share_d,
                    metric,
                    theme_requested=bool(theme_l1 or theme_l2),
                ),
                "二级主题数": diversity if status not in {"不适用", "未收录", "历史辖区"} and count else None,
                "父省": region.get("parent_province_name", ""),
            }
        )
    return pd.DataFrame(rows)


def _matrix_display(
    status: str,
    count: int,
    diversity: int,
    share_n: int,
    share_d: int,
    metric: str,
    *,
    theme_requested: bool,
) -> str:
    if status in {"不适用", "未收录"}:
        return status
    if status == "历史辖区" and count == 0:
        return "历史辖区"
    if metric == "share" and not theme_requested:
        return "需选择主题"
    if count == 0:
        return "筛选下无记录"
    if metric == "diversity":
        return str(diversity)
    if metric == "share":
        if share_d == 0:
            return "筛选下无记录"
        return f"{share_n}/{share_d}"
    return str(count)


def tool_table(frame: pd.DataFrame) -> pd.DataFrame:
    total = len(frame)
    text = (frame["title"].fillna("") + " " + frame["scope"].fillna("")) if total else pd.Series(dtype=str)
    rows = []
    for name, keywords in TOOL_RULES:
        if total == 0:
            hits = 0
        else:
            mask = pd.Series(False, index=frame.index)
            for word in keywords:
                mask = mask | text.str.contains(word, regex=False)
            hits = int(mask.sum())
        rows.append(
            {
                "工具线索": name,
                "命中": hits,
                "分母": total,
                "线索占比": _share(hits, total),
                "说明": "标题和适用范围中的词，多条线索可同时命中",
            }
        )
    return pd.DataFrame(rows)


def find_curated(policies: pd.DataFrame, city: str, document_no: str) -> pd.DataFrame:
    frame = policies.copy()
    return frame[(frame["prefecture_name"] == city) & (_clean(frame["document_no"]) == _clean(pd.Series([document_no])).iloc[0])].copy()


def chain_table(chains: pd.DataFrame, chain_id: str) -> pd.DataFrame:
    frame = chains[chains["chain_id"] == chain_id].copy()
    if frame.empty:
        return frame
    frame["_step"] = pd.to_numeric(frame["step"], errors="coerce")
    frame = frame.sort_values(["_step", "node_id"]).drop(columns="_step")
    frame["连线"] = frame.apply(lambda row: edge_note(str(row["relation_type"]), str(row["edge_label"])), axis=1)
    frame["出处"] = frame["source_url"].map(lambda value: "" if _blank(value) else str(value))
    return frame


def edge_note(relation: str, edge_label: str) -> str:
    label = "" if _blank(edge_label) or edge_label == "nan" else edge_label
    if relation == "start":
        return "起点"
    if relation == "explicit_or_approval":
        if "审批" in label:
            kind = "审批"
        elif "承接" in label or "引" in label:
            kind = "引文承接"
        else:
            kind = "引文承接或审批"
        return f"实线 · {kind}" + (f" · {label}" if label else "")
    if relation == "related_noncausal":
        return "虚线 · 主题相关，不是直接承接" + (f" · {label}" if label else "")
    if relation == "unverified":
        return "待核 · 证据不足，不连成承接"
    return relation or "待核"


def execution_stage(code: str) -> str:
    text = "" if _blank(code) else str(code).strip()
    if text in CANONICAL_STAGES:
        return text
    return UNMARKED_STAGE


def execution_summary(execution: pd.DataFrame, taxonomy: pd.DataFrame) -> pd.DataFrame:
    labels = dict(zip(taxonomy["code"], taxonomy["label"], strict=False)) if not taxonomy.empty else {}
    work = execution.copy()
    work["阶段"] = work["stage_code"].map(execution_stage)
    rows = []
    for code in CANONICAL_STAGES:
        rows.append({"阶段码": code, "阶段": labels.get(code, code), "条数": int((work["阶段"] == code).sum())})
    rows.append({"阶段码": "", "阶段": UNMARKED_STAGE, "条数": int((work["阶段"] == UNMARKED_STAGE).sum())})
    return pd.DataFrame(rows)


def search_policies(
    policies: pd.DataFrame,
    *,
    years: list[str] | None = None,
    province_code: str = "",
    prefecture_code: str = "",
    theme_l1: str = "",
    theme_l2: str = "",
    title: str = "",
    document_no: str = "",
    level: str = "",
    include_partial: bool = True,
    include_historical: bool = False,
) -> pd.DataFrame:
    frame = policy_universe(
        policies,
        include_partial=include_partial,
        include_historical=include_historical,
        years=years,
        theme_l1=theme_l1,
    )
    if level:
        frame = frame[frame["level"] == level]
    if prefecture_code:
        frame = frame[frame["prefecture_code"] == prefecture_code]
    elif province_code:
        frame = frame[frame["province_code"] == province_code]
    if theme_l2:
        frame = frame[_matches_l2(frame, theme_l2)]
    if title.strip():
        frame = frame[frame["title"].str.contains(title.strip(), regex=False)]
    if document_no.strip():
        needle = _clean(pd.Series([document_no])).iloc[0]
        frame = frame[_clean(frame["document_no"]).str.contains(needle, regex=False)]
    if frame.empty:
        return frame
    order = {"国家级": 0, "省级": 1, "地级": 2}
    frame = frame.copy()
    frame["_level"] = frame["level"].map(lambda value: order.get(value, 9))
    frame["_year"] = pd.to_numeric(frame["year"], errors="coerce")
    return frame.sort_values(["_level", "_year", "title"], ascending=[True, False, True]).drop(columns=["_level", "_year"])


def theme_labels(taxonomy: pd.DataFrame) -> dict[str, str]:
    policy = taxonomy[taxonomy["record_type"] == "policy_theme"]
    return dict(zip(policy["code"], policy["family_label"].where(policy["code"] == policy["family_code"], policy["label"]), strict=False))


def family_options(taxonomy: pd.DataFrame) -> list[tuple[str, str]]:
    rows = []
    seen = set()
    policy = taxonomy[taxonomy["record_type"] == "policy_theme"]
    for _, row in policy.iterrows():
        if row["family_code"] in seen:
            continue
        seen.add(row["family_code"])
        rows.append((row["family_code"], f"{row['family_code']} {row['family_label']}"))
    return rows


def l2_options(taxonomy: pd.DataFrame, family: str = "") -> list[tuple[str, str]]:
    policy = taxonomy[taxonomy["record_type"] == "policy_theme"]
    if family:
        policy = policy[policy["family_code"] == family]
    return [(row["code"], f"{row['code']} {row['label']}") for _, row in policy.iterrows()]


def _share(hits: int, total: int) -> float | None:
    if total <= 0:
        return None
    return hits / total


def _pp(n1: int, n1_total: int, n2: int, n2_total: int) -> float | None:
    if n1_total <= 0 or n2_total <= 0:
        return None
    return (n1 / n1_total - n2 / n2_total) * 100


def _blank(value: object) -> bool:
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except TypeError:
        pass
    return str(value).strip() == ""

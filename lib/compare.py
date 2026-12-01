from __future__ import annotations

import pandas as pd

RULE_SAME_PROVINCE = "同省非试点"
RULE_ZONE = "同省且治气暴露相近"


def ym(year: int, month: int) -> int:
    return int(year) * 100 + int(month)


def in_window(frame: pd.DataFrame, start: tuple[int, int], end: tuple[int, int]) -> pd.DataFrame:
    key = frame["年"] * 100 + frame["月"]
    return frame[(key >= ym(*start)) & (key <= ym(*end))].copy()


def controls_for(roster: pd.DataFrame, pilot: str, rule: str, zones: pd.DataFrame) -> tuple[list[str], str]:
    row = roster.loc[roster["标准城市名"] == pilot]
    if row.empty:
        return [], "名录中没有这座试点"
    province = row.iloc[0]["省份"]
    pool = roster[(roster["省份"] == province) & roster["同省对照资格"]]
    if rule == RULE_SAME_PROVINCE:
        if pool.empty:
            return [], "资格限制：同省没有可进入对照的非试点城市"
        return pool["标准城市名"].tolist(), ""
    if zones.empty:
        return [], "未放置治气分区表 panel/air_policy_zones.csv"
    pilot_zone = zones.loc[zones["标准城市名"] == pilot]
    if pilot_zone.empty or not str(pilot_zone.iloc[0]["分区"]).strip():
        return [], "数据不足：这座试点没有治气分区标记"
    zone_name = str(pilot_zone.iloc[0]["分区"]).strip()
    rule_name = str(pilot_zone.iloc[0]["分区规则"]).strip()
    marked = set(zones.loc[zones["分区"] == zone_name, "标准城市名"])
    matched = pool[pool["标准城市名"].isin(marked)]
    if matched.empty:
        return [], f"资格限制：同省没有同属「{zone_name}」的非试点城市。分区规则：{rule_name or '表内未写规则名称'}"
    return matched["标准城市名"].tolist(), rule_name


def city_month(month: pd.DataFrame, pollutant: str) -> pd.DataFrame:
    part = month[month["污染物代码"] == pollutant][["标准城市名", "年", "月", "浓度", "有效天数", "单位"]].copy()
    return part


def pair_months(month: pd.DataFrame, roster: pd.DataFrame, pollutant: str, pilot_names: list[str], rule: str, zones: pd.DataFrame) -> pd.DataFrame:
    values = city_month(month, pollutant)
    rows = []
    notes = []
    unit = ""
    if not values.empty:
        unit = str(values["单位"].dropna().iloc[0]) if values["单位"].notna().any() else ""
    for pilot in pilot_names:
        controls, reason = controls_for(roster, pilot, rule, zones)
        if not controls:
            notes.append({"试点": pilot, "状态": reason, "对照名单": ""})
            continue
        treated = values[values["标准城市名"] == pilot][["年", "月", "浓度", "有效天数"]].rename(
            columns={"浓度": "试点浓度", "有效天数": "试点有效天数"}
        )
        donor = values[values["标准城市名"].isin(controls)]
        if donor.empty:
            notes.append({"试点": pilot, "状态": "数据不足：对照城市没有这个污染物的月度记录", "对照名单": "、".join(controls)})
            continue
        grouped = donor.groupby(["年", "月"], as_index=False).agg(
            对照浓度=("浓度", "mean"),
            对照城市数=("浓度", "count"),
        )
        merged = treated.merge(grouped, on=["年", "月"], how="left")
        merged.insert(0, "试点", pilot)
        merged["对照名单"] = "、".join(controls)
        merged["对照资格数"] = len(controls)
        rows.append(merged)
        notes.append({"试点": pilot, "状态": "已纳入", "对照名单": "、".join(controls)})
    detail = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(
        columns=["试点", "年", "月", "试点浓度", "试点有效天数", "对照浓度", "对照城市数", "对照名单", "对照资格数"]
    )
    return detail, pd.DataFrame(notes), unit


def calendar_change(frame: pd.DataFrame, value_column: str, pre: tuple[tuple[int, int], tuple[int, int]], post: tuple[tuple[int, int], tuple[int, int]]) -> dict:
    before = in_window(frame, *pre)
    after = in_window(frame, *post)
    deltas = []
    months = []
    pre_n = 0
    post_n = 0
    for month in range(1, 13):
        left = before.loc[before["月"] == month, value_column].dropna()
        right = after.loc[after["月"] == month, value_column].dropna()
        if left.empty or right.empty:
            continue
        deltas.append(float(right.mean() - left.mean()))
        months.append(month)
        pre_n += int(len(left))
        post_n += int(len(right))
    if not deltas:
        return {"变化": None, "日历月": [], "前期观测": 0, "后期观测": 0}
    return {
        "变化": float(sum(deltas) / len(deltas)),
        "日历月": months,
        "前期观测": pre_n,
        "后期观测": post_n,
    }


def city_changes(detail: pd.DataFrame, pre, post) -> pd.DataFrame:
    rows = []
    if detail.empty:
        return pd.DataFrame(columns=["试点", "试点变化", "对照变化", "变化之差", "日历月", "前期观测", "后期观测", "对照名单"])
    for pilot, part in detail.groupby("试点"):
        own = calendar_change(part, "试点浓度", pre, post)
        other = calendar_change(part, "对照浓度", pre, post)
        gap = None
        if own["变化"] is not None and other["变化"] is not None:
            gap = own["变化"] - other["变化"]
        rows.append({
            "试点": pilot,
            "试点变化": own["变化"],
            "对照变化": other["变化"],
            "变化之差": gap,
            "日历月": "、".join(str(item) for item in own["日历月"]),
            "前期观测": own["前期观测"],
            "后期观测": own["后期观测"],
            "对照名单": part["对照名单"].iloc[0],
            "对照资格数": int(part["对照资格数"].iloc[0]),
        })
    return pd.DataFrame(rows)


def group_change(changes: pd.DataFrame) -> dict:
    usable = changes.dropna(subset=["试点变化", "对照变化"]) if not changes.empty else changes
    if usable.empty:
        return {"试点变化": None, "对照变化": None, "变化之差": None, "试点数": 0}
    return {
        "试点变化": float(usable["试点变化"].mean()),
        "对照变化": float(usable["对照变化"].mean()),
        "变化之差": float(usable["变化之差"].mean()),
        "试点数": int(len(usable)),
    }


def plotted(detail: pd.DataFrame, display) -> pd.DataFrame:
    if detail.empty:
        return pd.DataFrame(columns=["年", "月", "年月", "试点均值", "对照均值", "纳入试点数"])
    window = in_window(detail, *display)
    rows = []
    for (year, month), part in window.groupby(["年", "月"]):
        both = part.dropna(subset=["试点浓度", "对照浓度"])
        rows.append({
            "年": int(year),
            "月": int(month),
            "年月": f"{int(year):04d}-{int(month):02d}",
            "试点均值": float(both["试点浓度"].mean()) if len(both) else None,
            "对照均值": float(both["对照浓度"].mean()) if len(both) else None,
            "纳入试点数": int(len(both)),
        })
    return pd.DataFrame(rows).sort_values(["年", "月"])


def supported_pilots(changes: pd.DataFrame) -> list[str]:
    if changes.empty:
        return []
    return changes.loc[changes["变化之差"].notna(), "试点"].tolist()

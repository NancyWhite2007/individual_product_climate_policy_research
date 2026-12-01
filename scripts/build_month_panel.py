# 从已核过的日度空气质量和月度气象整理部署用的轻量月表。
# 不改原始日表。某月有效日不足 HJ 663 下限时，浓度留空，保留有效天数。

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT.parent
RESEARCH = COURSE / "气候金融项目（research）"
AIR_DAY = RESEARCH / "空气质量_quotsoft" / "city_day_air.csv"
POL_DAY = RESEARCH / "空气质量_quotsoft" / "city_day_air_pollutants.csv"
COORDS = RESEARCH / "气象_ERA5" / "city_coordinates.csv"
WEATHER = RESEARCH / "气象_ERA5" / "city_month_weather.csv"
SCM = RESEARCH / "试点合成控制"
ITS = RESEARCH / "试点城市自身反事实ITS"
OUT = ROOT / "panel"
PARENTS = {"大连", "青岛", "武汉", "深圳", "广州", "重庆", "成都", "眉山", "西安", "咸阳", "北京", "上海"}

POLLUTANTS = {
    "PM25": ("PM25自然日日均", "微克/立方米", "PM2.5"),
    "PM10": ("PM10自然日日均", "微克/立方米", "PM10"),
    "NO2": ("NO2自然日日均", "微克/立方米", "NO2"),
    "SO2": ("SO2自然日日均", "微克/立方米", "SO2"),
    "O3": ("O3自然日日均", "微克/立方米", "O3小时均值"),
    "O3_8h": ("O3日最大8小时", "微克/立方米", "O3日最大8小时"),
    "CO": ("CO自然日日均", "毫克/立方米", "CO"),
    "AQI": ("AQI自然日日均", "无量纲", "AQI"),
}


def month_keeps(month: int, days: int) -> bool:
    if month == 2:
        return days >= 25
    return days >= 27


def main() -> None:
    missing = [str(path) for path in (AIR_DAY, COORDS) if not path.exists()]
    if missing:
        raise SystemExit("缺少日度空气质量或城市名录：\n" + "\n".join(missing))
    OUT.mkdir(parents=True, exist_ok=True)
    air = pd.read_csv(
        AIR_DAY,
        usecols=["标准城市名", "日期", "NO2自然日日均", "PM25自然日日均"],
        encoding="utf-8-sig",
    )
    if POL_DAY.exists():
        extra = pd.read_csv(
            POL_DAY,
            usecols=["标准城市名", "日期", "PM10自然日日均", "SO2自然日日均", "O3自然日日均", "O3日最大8小时", "CO自然日日均", "AQI自然日日均"],
            encoding="utf-8-sig",
        )
        air = air.merge(extra, on=["标准城市名", "日期"], how="left")
    air["日期"] = pd.to_datetime(air["日期"])
    air["年"] = air["日期"].dt.year
    air["月"] = air["日期"].dt.month
    air = air[(air["年"] >= 2017) & (air["年"] <= 2024)]
    pieces = []
    for code, (column, unit, label) in POLLUTANTS.items():
        if column not in air.columns:
            continue
        part = air[["标准城市名", "年", "月", column]].copy()
        grouped = part.groupby(["标准城市名", "年", "月"], as_index=False).agg(
            有效天数=(column, "count"),
            浓度=(column, "mean"),
        )
        grouped["污染物代码"] = code
        grouped["污染物"] = label
        grouped["单位"] = unit
        grouped["月份达标"] = [month_keeps(month, days) for month, days in zip(grouped["月"], grouped["有效天数"])]
        grouped.loc[~grouped["月份达标"], "浓度"] = pd.NA
        pieces.append(grouped.drop(columns=["月份达标"]))
    month = pd.concat(pieces, ignore_index=True)
    coords = pd.read_csv(COORDS, encoding="utf-8-sig", dtype=str).fillna("")
    coords = coords.drop_duplicates("标准城市名", keep="first")
    pilots = set(coords.loc[coords["样本角色"] == "整市试点", "标准城市名"])
    roster = coords[["标准城市名", "省份", "行政区划代码", "样本角色"]].rename(columns={"行政区划代码": "城市代码"})
    roster["整市试点"] = roster["标准城市名"].isin(pilots)
    roster["母城排除"] = roster["标准城市名"].isin(PARENTS)
    roster["同省对照资格"] = (roster["样本角色"] == "同省候选对照") & ~roster["母城排除"] & ~roster["整市试点"]
    roster["排除原因"] = ""
    roster.loc[roster["母城排除"], "排除原因"] = "功能区试点所在母城，不进入同省非试点对照"
    roster.loc[roster["整市试点"], "排除原因"] = "整市试点"
    month = month.merge(roster[["标准城市名", "城市代码", "省份"]], on="标准城市名", how="left")
    dup = month.duplicated(["城市代码", "标准城市名", "年", "月", "污染物代码"]).sum()
    month.to_csv(OUT / "city_month_air.csv.gz", index=False, encoding="utf-8-sig")
    roster.to_csv(OUT / "roster.csv", index=False, encoding="utf-8-sig")
    copied = []
    for folder, names in (
        (SCM, ("scm_fit.csv", "scm_weights.csv", "scm_path.csv", "scm_gap.csv")),
        (ITS, ("its_city_estimates.csv", "its_pooled_estimates.csv", "its_counterfactual.csv")),
    ):
        for name in names:
            source = folder / name
            if source.exists():
                target = OUT / name
                target.write_bytes(source.read_bytes())
                copied.append(name)
    weather_rows = 0
    if WEATHER.exists():
        weather = pd.read_csv(WEATHER, encoding="utf-8-sig", dtype={"城市代码": str})
        keep = [
            "城市代码", "标准城市名", "省份", "年", "月",
            "月均温_摄氏度", "气温有效天数", "月降水_毫米", "降水有效天数",
            "月均风速_米每秒", "风速有效天数",
        ]
        weather = weather[keep]
        weather.to_csv(OUT / "city_month_weather.csv.gz", index=False, encoding="utf-8-sig")
        weather_rows = len(weather)
    manifest = {
        "空气月表行数": int(len(month)),
        "城市数": int(month["标准城市名"].nunique()),
        "重复键": int(dup),
        "整市试点": sorted(pilots),
        "同省对照城市数": int(roster["同省对照资格"].sum()),
        "气象月表行数": weather_rows,
        "已复制结果": copied,
        "污染物": sorted(month["污染物代码"].unique()),
        "未放置": [
            "panel/air_policy_zones.csv（标准城市名,分区规则,分区）",
            "panel/industry_dust_2017_2019.csv（城市代码,标准城市名,年份,工业烟粉尘,单位,来源）",
            "panel/did.csv",
            "panel/quarterly_event.csv",
            "panel/placebo.csv",
        ],
        "月份规则": "非2月至少27个有效日，2月至少25个有效日，否则浓度为空",
        "来源日表": str(AIR_DAY),
        "来源附加污染物": str(POL_DAY) if POL_DAY.exists() else "",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

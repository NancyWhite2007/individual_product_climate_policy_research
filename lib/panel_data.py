from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "panel"
PILOT_ORDER = ["保定", "太原", "长治", "包头", "阜新", "丽水", "滁州", "三明", "信阳", "湘潭", "柳州", "兰州"]


def panel_dir() -> Path:
    return PANEL


def load_manifest() -> dict:
    path = PANEL / "manifest.json"
    if not path.exists():
        return {}
    import json
    return json.loads(path.read_text(encoding="utf-8"))


def load_month() -> pd.DataFrame:
    path = PANEL / "city_month_air.csv.gz"
    if not path.exists():
        return pd.DataFrame()
    frame = pd.read_csv(path, dtype={"城市代码": str}, encoding="utf-8-sig")
    frame["浓度"] = pd.to_numeric(frame["浓度"], errors="coerce")
    frame["有效天数"] = pd.to_numeric(frame["有效天数"], errors="coerce")
    return frame


def load_roster() -> pd.DataFrame:
    path = PANEL / "roster.csv"
    if not path.exists():
        return pd.DataFrame()
    frame = pd.read_csv(path, dtype={"城市代码": str}, encoding="utf-8-sig")
    for column in ("整市试点", "同省对照资格", "母城排除"):
        frame[column] = frame[column].astype(str).isin(["True", "true", "1"])
    return frame


def load_zones() -> pd.DataFrame:
    path = PANEL / "air_policy_zones.csv"
    if not path.exists():
        return pd.DataFrame()
    frame = pd.read_csv(path, dtype=str, encoding="utf-8-sig").fillna("")
    needed = {"标准城市名", "分区规则", "分区"}
    if not needed.issubset(frame.columns):
        return pd.DataFrame()
    return frame


def load_weather() -> pd.DataFrame:
    path = PANEL / "city_month_weather.csv.gz"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype={"城市代码": str}, encoding="utf-8-sig")


def load_table(name: str) -> pd.DataFrame:
    path = PANEL / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, encoding="utf-8-sig")


def pollutants(month: pd.DataFrame) -> pd.DataFrame:
    if month.empty:
        return pd.DataFrame(columns=["污染物代码", "污染物", "单位"])
    return month[["污染物代码", "污染物", "单位"]].drop_duplicates().sort_values("污染物代码")


def pilots(roster: pd.DataFrame) -> list[str]:
    names = roster.loc[roster["整市试点"], "标准城市名"].tolist()
    ordered = [name for name in PILOT_ORDER if name in names]
    ordered.extend(sorted(set(names) - set(ordered)))
    return ordered

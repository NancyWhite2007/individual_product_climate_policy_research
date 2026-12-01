import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.compare import RULE_SAME_PROVINCE, RULE_ZONE, city_changes, controls_for, pair_months, supported_pilots
from lib.panel_data import load_month, load_roster, load_zones

month = load_month()
roster = load_roster()
zones = load_zones()
pilots = ["保定", "太原", "长治", "包头", "阜新", "丽水", "滁州", "三明", "信阳", "湘潭", "柳州", "兰州"]
pre = ((2017, 1), (2020, 12))
post = ((2023, 1), (2024, 12))

def series_for(code):
    detail, _, unit = pair_months(month, roster, code, pilots, RULE_SAME_PROVINCE, zones)
    return detail, unit

pm25, unit25 = series_for("PM25")
pm10, unit10 = series_for("PM10")
assert unit25 == "微克/立方米" and unit10 == "微克/立方米"
assert not pm25["试点浓度"].equals(pm10["试点浓度"])
left, left_notes, _ = pair_months(month, roster, "PM25", pilots, RULE_SAME_PROVINCE, zones)
right, right_notes, _ = pair_months(month, roster, "PM25", pilots, RULE_ZONE, zones)
assert zones.empty
assert (right_notes["状态"].str.contains("未放置")).all()
left_changes = city_changes(left, pre, post)
right_changes = city_changes(right, pre, post)
common = set(supported_pilots(left_changes)) & set(supported_pilots(right_changes))
assert common == set()

baoding = left[(left["试点"] == "保定")].copy()
controls, reason = controls_for(roster, "保定", RULE_SAME_PROVINCE, zones)
assert reason == "" and "石家庄" in controls and "北京" not in controls

def hand(frame, column):
    deltas = []
    for month_no in range(1, 13):
        before = frame[(frame["月"] == month_no) & (frame["年"].between(2017, 2020))][column].dropna()
        after = frame[(frame["月"] == month_no) & (frame["年"].between(2023, 2024))][column].dropna()
        if len(before) and len(after):
            deltas.append(after.mean() - before.mean())
    return sum(deltas) / len(deltas)

got = left_changes.loc[left_changes["试点"] == "保定"].iloc[0]
assert abs(got["试点变化"] - hand(baoding, "试点浓度")) < 1e-9
assert abs(got["对照变化"] - hand(baoding, "对照浓度")) < 1e-9
assert abs(got["变化之差"] - (got["试点变化"] - got["对照变化"])) < 1e-9
one = left_notes.loc[left_notes["试点"] == "保定"].iloc[0]
assert one["对照名单"]
print("ok", round(got["试点变化"], 3), round(got["对照变化"], 3), round(got["变化之差"], 3), "controls", len(controls))

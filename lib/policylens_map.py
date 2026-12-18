"""Display the unaltered standard map with a separate interactive policy layer."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

SOURCE = "https://ciss.tsinghua.edu.cn/info/new_ChinaForumycrc/12265"
APPROVAL = "GS(2019)1830"
WIDTH, HEIGHT = 1268, 925
# Approximate label centers in the original image. They are not boundary data.
CENTERS = {
    "110000": (773, 352), "120000": (825, 385), "130000": (786, 425),
    "140000": (730, 432), "150000": (663, 355), "210000": (878, 335),
    "220000": (939, 287), "230000": (928, 208), "310000": (906, 540),
    "320000": (859, 499), "330000": (871, 587), "340000": (815, 541),
    "350000": (829, 645), "360000": (792, 618), "370000": (812, 449),
    "410000": (735, 491), "420000": (742, 551), "430000": (719, 625),
    "440000": (785, 694), "450000": (666, 706), "460000": (686, 797),
    "500000": (646, 586), "510000": (567, 554), "520000": (626, 635),
    "530000": (548, 678), "540000": (336, 490), "610000": (680, 465),
    "620000": (584, 426), "630000": (473, 446), "640000": (631, 422),
    "650000": (329, 331),
}
PALETTE = ("#7bac9d", "#438775", "#206956", "#104939")


def metric_values(frame):
    labels = frame["展示"].astype(str)
    parts = labels.str.extract(r"^(\d+)/(\d+)$")
    denominator = pd.to_numeric(parts[1], errors="coerce").replace(0, float("nan"))
    shares = pd.to_numeric(parts[0], errors="coerce") / denominator
    return shares.fillna(pd.to_numeric(labels, errors="coerce"))


@lru_cache(maxsize=1)
def _base_image():
    data = Path(__file__).with_name("china_standard_gs2019_1830.jpg").read_bytes()
    return b64encode(data).decode("ascii")


def atlas_url(state, code, drill=False):
    params = {"pa": code, **state, **({"pd": "1"} if drill else {})}
    return "/?" + urlencode(params, doseq=True)


def _pin_text(row):
    label = str(row["展示"])
    return f'{row["地区"]}：{label} · {row["状态"]}'


def china_map(frame, selected_code, state, metric_label):
    values = metric_values(frame)
    peak = values.max()
    pins = []
    for (_, row), value in zip(frame.iterrows(), values, strict=True):
        code = str(row["代码"])
        if code not in CENTERS:
            continue
        x, y = CENTERS[code]
        rank = min(3, max(0, int(4 * value / peak))) if pd.notna(value) and value > 0 else None
        color = PALETTE[rank] if rank is not None else "#697783" if pd.notna(value) else "#aab3b8"
        title = escape(_pin_text(row), quote=True)
        selected = " is-selected" if selected_code == code else ""
        url = escape(atlas_url(state, code), quote=True)
        pins.append(
            f'<a class="pl-map-pin{selected}" href="{url}" target="_top" title="{title}" aria-label="{title}"'
            f' style="--x:{100*x/WIDTH:.4f}%;--y:{100*y/HEIGHT:.4f}%;--pin:{color}">'
            '<span aria-hidden="true"></span></a>'
        )
    return (
        '<figure class="pl-map-figure"><div class="pl-map-canvas">'
        f'<img alt="中国标准地图，含完整图例和南海诸岛附图" '
        f'width="{WIDTH}" height="{HEIGHT}" src="data:image/jpeg;base64,{_base_image()}">'
        + "".join(pins)
        + '</div><figcaption class="pl-map-caption">'
        f'<div class="pl-map-key"><b>{escape(metric_label)}</b>'
        '<span>低</span><i class="pl-map-ramp" aria-hidden="true"></i><span>高</span>'
        '<span>灰点：零值或未收录，悬停区分</span></div>'
        f'<div>点击圆点看地区档案。圆点是政策数据，底图颜色不是数据。</div>'
        f'<div>底图：自然资源部监制，审图号 {APPROVAL} 号，底图未改动。'
        f'<a href="{SOURCE}" target="_blank" rel="noopener noreferrer">底图来源</a></div>'
        '</figcaption></figure>'
    )

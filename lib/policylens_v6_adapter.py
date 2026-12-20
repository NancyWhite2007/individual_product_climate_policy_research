"""Serve the final Sites layout inside the original Streamlit app.

Only the six public CSVs are read. No private Sites dataset is bundled.
"""

from collections import defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from lib.policylens_data import Bundle
from lib.policylens_insights import make_insights, chain_matches

FRONTEND = Path(__file__).with_name("policylens_v6")
_component = components.declare_component("PolicyLens", path=str(FRONTEND))


@lru_cache(maxsize=1)
def _geometry():
    with gzip.open(FRONTEND / "geometry.json.gz", "rt", encoding="utf-8") as source:
        return json.load(source)


def build_snapshot(bundle: Bundle) -> dict:
    map_assets = _geometry()
    national_provincial = [
        [
            p.policy_id, p.level, p.province_name if p.level == "省级" else "全国",
            p.title, p.issuer, p.document_no, p.theme_l2, "", p.tags_l2,
            p.signed_date_text, p.published_date_text, p.effective_date_text,
            p.scope, p.source_url, p.attachment_url, "",
        ]
        for p in bundle.national_provincial.itertuples(index=False)
    ]
    cities: dict[str, dict] = defaultdict(lambda: {"cities": {}, "rows": [], "shape": {}})
    historical = []
    for r in bundle.regions.itertuples(index=False):
        if r.level != "地级":
            continue
        cities[r.parent_province_code[:2]]["cities"][r.region_code] = [
            r.region_name,
            [int(r.policy_count or 0), int(r.partial_count or 0), int(r.execution_count or 0)],
        ]
        if r.historical == "1":
            historical.append(r.region_code)

    def add(code, parent, name, row):
        if not code or not parent:
            return
        shard = cities[parent[:2]]
        if code not in shard["cities"]:
            shard["cities"][code] = [name or code, [0, 0, 0]]
        shard["rows"].append(row)

    def sources(*urls):
        return list(dict.fromkeys(url for url in urls if url.startswith(("https://", "http://"))))

    for r in bundle.prefecture.itertuples(index=False):
        kind = 1 if r.record_status == "partial_scope" else 0
        add(r.prefecture_code, r.province_code, r.prefecture_name, [
            r.prefecture_code, kind, r.title, r.document_no, r.theme_l2,
            r.signed_date_text, r.published_date_text, r.effective_date_text, r.scope,
            sources(r.source_url, r.attachment_url), "", "", r.record_status, r.issuer,
        ])
    for r in bundle.execution.itertuples(index=False):
        add(r.prefecture_code, r.province_code, r.prefecture_name, [
            r.prefecture_code, 2, r.title, "", "", "", r.published_date_text, "", r.scope,
            sources(r.source_url, *r.other_source_urls.replace("；", ";").split(";")),
            r.stage_code, r.event_date_text, "", r.issuer,
        ])
    for province, block in cities.items():
        block["shape"] = {
            code: shape for code, shape in map_assets["shapes"].get(province, {}).items()
            if code in block["cities"] and code not in historical
        }
    matched, gaps = chain_matches(bundle)
    chain_branches = {}
    ordered = bundle.chains.sort_values(["chain_id", "step"], kind="stable")
    for r in ordered.itertuples(index=False):
        theme = r.chain_id.split("-", 1)[0]
        extra = r.other_sources.rsplit(" ", 1)
        node = {
            "id": r.node_id, "previous": r.previous_node_id, "step": r.step, "stepLabel": r.step_label,
            "title": r.title, "text": r.summary, "tag": r.evidence_label,
            "match": matched.get(r.node_id), "gap": gaps.get(r.node_id),
            "edge": r.edge_label, "url": r.source_url, "relation": r.relation_type,
            "more": [[extra[1], extra[0]]] if len(extra) == 2 and extra[1].startswith(("https://", "http://")) else [],
        }
        chain_branches.setdefault(theme, {}).setdefault(r.province_name, []).append(node)
    return {
        "chainBranches": chain_branches,
        "insights": make_insights(bundle),
        "data": national_provincial,
        "geo": map_assets["geo"],
        "cities": dict(cities),
        "index": {k: True for k in cities},
        "historical": historical,
        "prefectureCount": len(bundle.prefecture),
        "executionCount": len(bundle.execution),
        "dataStats": {
            "national": int((bundle.national_provincial["level"] == "国家级").sum()),
            "provincial": int((bundle.national_provincial["level"] == "省级").sum()),
            "prefectureMain": int((bundle.prefecture["record_status"] == "policy").sum()),
            "prefecturePartial": int((bundle.prefecture["record_status"] == "partial_scope").sum()),
            "execution": len(bundle.execution),
            "regionsCurrent": int(((bundle.regions["level"] == "地级") & (bundle.regions["historical"] == "0")).sum()),
            "regionsHistorical": int(((bundle.regions["level"] == "地级") & (bundle.regions["historical"] == "1")).sum()),
            "taxonomy": len(bundle.taxonomy),
            "chainBranches": int(bundle.chains["chain_id"].nunique()),
            "chainNodes": len(bundle.chains),
        },
        "dataChecks": list(bundle.checks),
        "snapshotDate": max(
            (
                str(value)
                for frame in (bundle.national_provincial, bundle.prefecture, bundle.execution)
                if "data_snapshot" in frame.columns
                for value in frame["data_snapshot"].astype(str)
                if value and value.lower() != "nan"
            ),
            default="",
        ),
    }


def render_v6(bundle: Bundle) -> None:
    st.html(
        '<style>.stApp{background:#f5f8f8}'
        '[data-testid="stHeader"]{display:none!important}'
        '[data-testid="stMainBlockContainer"]{max-width:none;padding:0!important}'
        'iframe[title$=".PolicyLens"]{display:block;border:none;width:100%}'
        '</style>'
    )
    _component(snapshot=build_snapshot(bundle), key="policylens-v6", default=None)

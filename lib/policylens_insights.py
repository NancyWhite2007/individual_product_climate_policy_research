"""Data-only views for the interactive policy analysis; no inferred links."""
from datetime import date
import re

from lib.policylens_data import dedup_policies, TOOL_RULES


def exact_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def make_insights(bundle):
    policies = dedup_policies(bundle.policies)
    records = []
    for r in policies.itertuples(index=False):
        records.append(dict(id=r.policy_id, level=r.level, province=r.province_name,
                            city=r.prefecture_name, historical=r.historical == "1",
                            partial=r.record_status == "partial_scope", year=r.year,
                            cat=r.theme_l2, tags=re.findall(r"[ABC]\d{2}", r.tags_l2),
                            title=r.title, no=r.document_no, url=r.source_url,
                            scope=r.scope, signed=r.signed_date_text, published=r.published_date_text))
    quality = []
    for level, frame in policies.groupby("level"):
        quality.append(dict(level=level, count=len(frame),
                            dated=int(frame.year.str.fullmatch(r"\d{4}").sum()),
                            linked=int(frame.source_url.str.match(r"https?://").sum()),
                            classified=int(frame.theme_l2.isin(bundle.taxonomy.code).sum()),
                            tagged=int(frame.tags_l2.ne("").sum())))
    coverage = []
    current = bundle.regions[(bundle.regions.level == "地级") & (bundle.regions.historical == "0")]
    for province, frame in current.groupby("parent_province_name"):
        coverage.append(dict(province=province, units=len(frame),
                             covered=int(frame.snapshot_status.eq("has_snapshot_policy").sum())))
    return dict(records=records, quality=quality, coverage=coverage, toolRules=TOOL_RULES,
                rawCount=len(bundle.policies))


def chain_matches(bundle):
    """Only unique same-level matches by exact source URL or document number.
    Enforce province on non-national nodes; never infer from title or theme.
    """
    policies = dedup_policies(bundle.policies)
    matched = {}
    for n in bundle.chains.itertuples(index=False):
        level = {"1": "国家级", "2": "省级", "3": "地级"}.get(str(n.step))
        if not level or n.relation_type == "unverified":
            continue
        eligible = policies[policies.level.eq(level)]
        if level != "国家级":
            eligible = eligible[eligible.province_code.eq(n.province_code)]
        mask = eligible.source_url.eq(n.source_url) & eligible.source_url.ne("")
        mask |= eligible.document_no.eq(n.evidence_label) & eligible.document_no.ne("")
        found = eligible[mask]
        if len(found) == 1:
            r = found.iloc[0]
            matched[n.node_id] = dict(id=r.policy_id, title=r.title, url=r.source_url,
                                     signed=r.signed_date_text, published=r.published_date_text)
    result = {}
    for n in bundle.chains.itertuples(index=False):
        a, b = matched.get(n.previous_node_id), matched.get(n.node_id)
        if n.relation_type != "explicit_or_approval" or not a or not b:
            continue
        for basis in ("signed", "published"):
            start, end = exact_date(a[basis]), exact_date(b[basis])
            if start and end and end >= start:
                result[n.node_id] = dict(days=(end-start).days, basis=basis,
                                         start=start.isoformat(), end=end.isoformat(),
                                         fromTitle=a["title"], toTitle=b["title"],
                                         fromUrl=a["url"], toUrl=b["url"])
                break
    return matched, result

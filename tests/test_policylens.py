import unittest
from pathlib import Path

import pandas as pd

from lib.policylens_data import (
    CURATED_CASES,
    CANONICAL_STAGES,
    chain_table,
    city_split,
    composition,
    dedup_policies,
    emphasis_note,
    execution_stage,
    execution_summary,
    find_curated,
    load_bundle,
    matrix_frame,
    province_split,
    search_policies,
    tool_table,
)

ROOT = Path(__file__).resolve().parents[1]


class LogicTests(unittest.TestCase):
    def test_revision_is_not_merged_and_exact_copy_is(self):
        frame = pd.DataFrame(
            [
                _policy("地级", "210400", "抚政办规〔2025〕3号", "抚顺市空气质量方案"),
                _policy("地级", "210400", "抚政办规〔2025〕3号", "抚顺市空气质量方案"),
                _policy("地级", "210400", "抚政办规〔2025〕3号", "抚顺市空气质量方案（修订）"),
                _policy("地级", "210400", "", "无文号通知", signed="2024-01-01"),
                _policy("地级", "210400", "", "无文号通知", signed="2024-05-01"),
            ]
        )
        kept = dedup_policies(frame)
        self.assertEqual(len(kept), 4)

    def test_noncanonical_stage_is_not_inferred(self):
        self.assertEqual(execution_stage(""), "未标阶段")
        self.assertEqual(execution_stage("D06（银行放款）"), "未标阶段")
        self.assertEqual(execution_stage("D06"), "D06")

    def test_tool_shares_are_not_forced_to_one(self):
        frame = pd.DataFrame(
            [
                {"title": "锅炉整治补贴与绿色信贷", "scope": ""},
                {"title": "港口岸电", "scope": ""},
            ]
        )
        table = tool_table(frame)
        self.assertGreater(table["命中"].sum(), 2)
        self.assertNotIn("合计", set(table["工具线索"]))

    def test_emphasis_stops_below_five(self):
        table = pd.DataFrame([{"代码": "B", "类别": "治气", "甲n": 2, "甲N": 4, "乙n": 3, "乙N": 9, "百分点差": -10.0}])
        note = emphasis_note(table, "甲地", "乙地")
        self.assertIn("不自动概括", note)


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle(ROOT)
        if not cls.bundle.available:
            raise unittest.SkipTest(cls.bundle.message)

    def test_snapshot_counts_and_taxonomy(self):
        self.assertEqual(self.bundle.checks, [])
        themes = set(self.bundle.taxonomy.loc[self.bundle.taxonomy["record_type"] == "policy_theme", "family_code"])
        self.assertEqual(themes, {"A", "B", "C"})
        stages = set(self.bundle.taxonomy.loc[self.bundle.taxonomy["record_type"] == "execution_stage", "code"])
        self.assertEqual(stages, set(CANONICAL_STAGES))

    def test_liaoning_jiangsu_split_and_partial_toggle(self):
        liaoning = province_split(self.bundle.policies, self.bundle.regions, "210000")
        jiangsu = province_split(self.bundle.policies, self.bundle.regions, "320000")
        self.assertEqual((liaoning["provincial"], liaoning["prefecture"]), (12, 176))
        self.assertEqual((jiangsu["provincial"], jiangsu["prefecture"]), (12, 152))
        self.assertEqual(liaoning["provincial_display"], "12")
        self.assertEqual(liaoning["prefecture_display"], "176")
        liaoning_partial = province_split(self.bundle.policies, self.bundle.regions, "210000", include_partial=True)
        self.assertEqual(liaoning_partial["prefecture"], 221)
        self.assertGreater(liaoning_partial["prefecture"], liaoning["prefecture"])
        beijing = province_split(self.bundle.policies, self.bundle.regions, "110000")
        self.assertIn("不适用", beijing["prefecture_display"])
        self.assertNotEqual(beijing["prefecture_display"], "0")

    def test_execution_is_outside_policy_counts(self):
        policy_ids = set(self.bundle.policies["policy_id"])
        self.assertTrue(set(self.bundle.execution["evidence_id"]).isdisjoint(policy_ids))
        fushun = city_split(self.bundle.policies, self.bundle.regions, "210400")
        nanjing = city_split(self.bundle.policies, self.bundle.regions, "320100")
        self.assertEqual(fushun["own"], 21)
        self.assertEqual(nanjing["own"], 22)
        fushun_partial = city_split(self.bundle.policies, self.bundle.regions, "210400", include_partial=True)
        self.assertEqual(fushun_partial["own"], 28)

    def test_curated_documents_and_nanjing_chain_gap(self):
        for case in CURATED_CASES:
            found = find_curated(self.bundle.policies, case["city"], case["document_no"])
            self.assertEqual(len(found), 1)
            self.assertTrue(str(found.iloc[0]["source_url"]).startswith("http"))
        nodes = chain_table(self.bundle.chains, "air-320000")
        last = nodes.iloc[-1]
        self.assertEqual(last["relation_type"], "unverified")
        self.assertEqual(last["出处"], "")
        self.assertIn("待核", last["连线"])
        self.assertNotIn("explicit_or_approval", set(nodes.loc[nodes["step"] == "4", "relation_type"]))

    def test_matrix_does_not_paint_missing_as_zero(self):
        frame = matrix_frame(self.bundle.policies, self.bundle.regions, level="地级", parent_code="320000")
        missing = frame[frame["状态"] == "未收录"]
        self.assertFalse(missing.empty)
        self.assertTrue((missing["展示"] == "未收录").all())
        self.assertNotIn("0", set(missing["展示"]))
        outside = matrix_frame(self.bundle.policies, self.bundle.regions, level="省级")
        self.assertIn("不适用", set(outside.loc[outside["地区"] == "台湾省", "展示"]))

    def test_l2_denominator_is_the_same_year_corpus(self):
        table = composition(
            pd.DataFrame(),
            pd.DataFrame(),
            self.bundle.policies,
            "city",
            "210400",
            "320100",
            theme_l2="B01",
            taxonomy=self.bundle.taxonomy,
        )
        self.assertEqual(len(table), 1)
        self.assertEqual(int(table.iloc[0]["甲N"]), 21)
        self.assertEqual(int(table.iloc[0]["乙N"]), 22)
        self.assertLessEqual(int(table.iloc[0]["甲n"]), int(table.iloc[0]["甲N"]))

    def test_search_order_and_export_shape(self):
        found = search_policies(self.bundle.policies, title="空气质量持续改善", include_partial=True)
        self.assertFalse(found.empty)
        ranks = found["level"].map({"国家级": 0, "省级": 1, "地级": 2})
        self.assertTrue(ranks.is_monotonic_increasing)
        summary = execution_summary(self.bundle.execution, self.bundle.taxonomy)
        self.assertEqual(list(summary["阶段码"])[:-1], list(CANONICAL_STAGES))
        self.assertEqual(summary.iloc[-1]["阶段"], "未标阶段")
        self.assertGreater(int(summary.iloc[-1]["条数"]), 3)


def _policy(level, code, document_no, title, signed=""):
    return {
        "level": level,
        "province_code": "210000",
        "prefecture_code": code,
        "document_no": document_no,
        "title": title,
        "signed_date_text": signed,
        "published_date_text": "",
        "effective_date_text": "",
        "record_status": "policy",
        "historical": "0",
    }


if __name__ == "__main__":
    unittest.main()

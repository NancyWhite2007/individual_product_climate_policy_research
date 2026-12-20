import unittest
from lib.policylens_data import load_bundle
from lib.policylens_insights import make_insights, chain_matches, exact_date

class InsightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle()
        cls.payload = make_insights(cls.bundle)

    def test_records(self):
        rows = self.payload["records"]
        self.assertEqual(len(rows), 4047)
        self.assertEqual(len(set(r["id"] for r in rows)), len(rows))
        self.assertEqual(sum(r["partial"] for r in rows), 661)
        self.assertTrue(all(r["level"] in ("国家级","省级","地级") for r in rows))
        self.assertEqual(sum(r["level"] == "地级" and bool(r["tags"]) for r in rows), 0)

    def test_coverage(self):
        self.assertEqual(sum(r["units"] for r in self.payload["coverage"]), 333)
        self.assertEqual(sum(r["covered"] for r in self.payload["coverage"]), 322)
        self.assertEqual(sum(r["count"] for r in self.payload["quality"]), 4047)

    def test_dates(self):
        self.assertIsNone(exact_date("2024-02"))
        self.assertIsNone(exact_date("2024-02-31"))
        self.assertIsNone(exact_date("2024-01-01（备注）"))
        self.assertEqual(exact_date("2024-02-29").day, 29)

    def test_linked_edges(self):
        matched, gaps = chain_matches(self.bundle)
        self.assertEqual(len(gaps), 8)
        chains = self.bundle.chains.set_index("node_id")
        for node_id, gap in gaps.items():
            n = chains.loc[node_id]
            self.assertEqual(n.relation_type, "explicit_or_approval")
            self.assertIn(n.previous_node_id, matched)
            self.assertEqual(gap["days"], (exact_date(gap["end"])-exact_date(gap["start"])).days)
            self.assertGreaterEqual(gap["days"], 0)
        self.assertEqual(gaps["air-210000-2"]["days"], 214)

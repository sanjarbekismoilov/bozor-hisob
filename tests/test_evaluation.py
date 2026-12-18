"""Verify reproducible evaluation outputs, statistical rigor fields, and generated charts."""

import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


class TestEvaluationArtifacts(unittest.TestCase):
    def test_evaluation_summary_json_exists_and_verifies_h1_h2(self):
        path = RESULTS / "evaluation_summary.json"
        self.assertTrue(path.exists(), "Run evaluation/run_evaluation.py first")
        data = json.loads(path.read_text(encoding="utf-8"))

        overall = next(r for r in data["h1_parser_benchmark"]["by_tier"] if r["subset"] == "overall")
        self.assertEqual(overall["n"], 150)
        self.assertGreater(overall["domain_exact_pct"], overall["baseline_exact_pct"])
        self.assertTrue(overall["significant_alpha_0_05"])
        self.assertLess(overall["mcnemar_p_value"], 0.05)
        self.assertLess(overall["domain_ci95_low"], overall["domain_exact_pct"])
        self.assertGreater(overall["domain_ci95_high"], overall["domain_exact_pct"])

        lat = data["h1_parser_benchmark"]["latency_ms"]["domain_parser"]
        self.assertLess(lat["p95_ms"], 50.0)

        sale_effort = next(r for r in data["h1_interaction_effort"] if r["transaction_type"] == "sale")
        self.assertLess(sale_effort["voice_expected_overall_steps"], sale_effort["manual_form_steps"])

        h2 = data["h2_breakeven_simulation"]
        self.assertEqual(h2["scenario_count"], 24)
        self.assertGreater(h2["underpricing_flagged_adjusted"], h2["underpricing_flagged_naive"])
        self.assertGreater(h2["ceiling_breached_adjusted"], h2["ceiling_breached_naive"])
        self.assertGreater(h2["price_gap_uzs_median"], 0.0)

    def test_all_csv_and_chart_outputs_exist(self):
        expected_csvs = [
            "parser_comparison_by_tier.csv",
            "parser_error_analysis.csv",
            "interaction_effort.csv",
            "breakeven_scenarios.csv",
            "spoilage_switch_points.csv",
        ]
        for fname in expected_csvs:
            p = RESULTS / fname
            self.assertTrue(p.exists(), f"Missing {fname}")
            with open(p, "r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertGreater(len(rows), 0, f"Empty CSV: {fname}")

        expected_charts = [
            "fig_parser_accuracy_by_tier.png",
            "fig_interaction_steps.png",
            "fig_spoilage_breakeven_curve.png",
        ]
        for cname in expected_charts:
            cp = RESULTS / "charts" / cname
            self.assertTrue(cp.exists(), f"Missing chart {cname}")
            self.assertGreater(cp.stat().st_size, 15000, f"Suspiciously small PNG: {cname}")


if __name__ == "__main__":
    unittest.main()

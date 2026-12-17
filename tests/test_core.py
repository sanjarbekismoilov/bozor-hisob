"""Wave 1 automated verification suite for Bozor Hisob datasets, parsers, and break-even math."""

import csv
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bozor_hisob import (  # noqa: E402
    BatchState,
    evaluate_trading_scenario,
    load_catalog,
    parse_baseline_utterance,
    parse_uzbek_utterance,
    spoilage_switch_point_pct,
)


class TestDatasetsIntegrity(unittest.TestCase):
    def test_catalog_has_five_products_with_required_fields(self):
        catalog = load_catalog()
        self.assertEqual(len(catalog), 5)
        ids = {p["id"] for p in catalog}
        self.assertEqual(ids, {"uzum", "mayiz", "olma", "anor", "gilos"})
        for p in catalog:
            self.assertGreater(p["default_purchase_price_uzs"], 0)
            self.assertGreater(p["default_market_ceiling_uzs"], p["default_purchase_price_uzs"])
            self.assertTrue(p["aliases"])

    def test_utterance_corpus_schema_and_balance(self):
        csv_path = ROOT / "data" / "uzbek_utterances.csv"
        with open(csv_path, "r", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))

        self.assertEqual(len(rows), 150)
        tier_counts = Counter(r["tier"] for r in rows)
        self.assertEqual(tier_counts["clean_latin"], 50)
        self.assertEqual(tier_counts["cyrillic_and_colloquial"], 50)
        self.assertEqual(tier_counts["simulated_asr_noise"], 50)

        action_counts = Counter(r["expected_action"] for r in rows)
        self.assertEqual(action_counts["sale"], 90)
        self.assertEqual(action_counts["spoilage"], 36)
        self.assertEqual(action_counts["restock"], 12)
        self.assertEqual(action_counts["invalid"], 12)

        for r in rows:
            self.assertEqual(r["source_type"], "author_constructed_synthetic")
            self.assertEqual(r["date_captured"], "2026-12-17")

    def test_trading_day_scenarios_integrity(self):
        sc_path = ROOT / "data" / "trading_day_scenarios.json"
        with open(sc_path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        scenarios = payload["scenarios"]
        self.assertEqual(len(scenarios), 24)
        for sc in scenarios:
            res = evaluate_trading_scenario(sc)
            self.assertGreaterEqual(res["final_remaining_kg"], 0.0)


class TestUzbekParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    def test_clean_latin_sale_and_spoilage(self):
        r1 = parse_uzbek_utterance("1.5 kilo uzum 45 mingga sotdim", self.catalog)
        self.assertEqual(r1.action, "sale")
        self.assertEqual(r1.product, "uzum")
        self.assertAlmostEqual(r1.qty_kg, 1.5)
        self.assertEqual(r1.amount_uzs, 45000)

        r2 = parse_uzbek_utterance("500 gramm gilos chiridi", self.catalog)
        self.assertEqual(r2.action, "spoilage")
        self.assertEqual(r2.product, "gilos")
        self.assertAlmostEqual(r2.qty_kg, 0.5)
        self.assertEqual(r2.amount_uzs, 0)

    def test_cyrillic_and_spoken_numerals(self):
        r1 = parse_uzbek_utterance("2 кило узум 55 мингга сотдим", self.catalog)
        self.assertEqual((r1.action, r1.product, r1.qty_kg, r1.amount_uzs), ("sale", "uzum", 2.0, 55000))

        r2 = parse_uzbek_utterance("bir yarim kilo uzum qirq besh mingga sotdim", self.catalog)
        self.assertEqual((r2.action, r2.product, r2.qty_kg, r2.amount_uzs), ("sale", "uzum", 1.5, 45000))

        r3 = parse_uzbek_utterance("yarim kilo uzum chirib ketdi", self.catalog)
        self.assertEqual((r3.action, r3.product, r3.qty_kg, r3.amount_uzs), ("spoilage", "uzum", 0.5, 0))

        r4 = parse_uzbek_utterance("chorak kilo mayiz o'n besh mingga berdim", self.catalog)
        self.assertEqual((r4.action, r4.product, r4.qty_kg, r4.amount_uzs), ("sale", "mayiz", 0.25, 15000))

    def test_asr_noise_and_self_correction(self):
        r1 = parse_uzbek_utterance("1 5 kilo uzim 45 mingga sotdim", self.catalog)
        self.assertEqual((r1.action, r1.product, r1.qty_kg, r1.amount_uzs), ("sale", "uzum", 1.5, 45000))

        r2 = parse_uzbek_utterance("500 gr gelos 19 000 somga sotdim", self.catalog)
        self.assertEqual((r2.action, r2.product, r2.qty_kg, r2.amount_uzs), ("sale", "gilos", 0.5, 19000))

        r3 = parse_uzbek_utterance("on besh yuz emas 1 5 kg olma 22 ming berdim", self.catalog)
        self.assertEqual((r3.action, r3.product, r3.qty_kg, r3.amount_uzs), ("sale", "olma", 1.5, 22000))

        r4 = parse_uzbek_utterance("2 kilo uzim cheridi", self.catalog)
        self.assertEqual((r4.action, r4.product, r4.qty_kg, r4.amount_uzs), ("spoilage", "uzum", 2.0, 0))

    def test_invalid_chatter_rejected(self):
        for phrase in ("salom aka yaxshimisiz", "uzum qancha turadi", "ака нархи неча пул", "allo eshitilyaptimi"):
            r = parse_uzbek_utterance(phrase, self.catalog)
            self.assertEqual(r.action, "invalid", msg=f"Should reject chatter: {phrase}")

    def test_baseline_works_on_clean_latin_and_misses_cyrillic(self):
        b1 = parse_baseline_utterance("1.5 kilo uzum 45 mingga sotdim", self.catalog)
        self.assertEqual((b1.action, b1.product, b1.qty_kg, b1.amount_uzs), ("sale", "uzum", 1.5, 45000))

        b2 = parse_baseline_utterance("2 кило узум 55 мингга сотдим", self.catalog)
        self.assertEqual(b2.action, "invalid")

    def test_domain_parser_outperforms_baseline_on_full_corpus(self):
        csv_path = ROOT / "data" / "uzbek_utterances.csv"
        with open(csv_path, "r", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))

        def is_exact(res, row):
            exp_action = row["expected_action"]
            if res.action != exp_action:
                return False
            if exp_action == "invalid":
                return True
            exp_prod = row["expected_product"]
            exp_qty = float(row["expected_qty_kg"])
            exp_amt = int(row["expected_amount_uzs"])
            return (
                res.product == exp_prod
                and res.qty_kg is not None
                and abs(res.qty_kg - exp_qty) < 1e-4
                and res.amount_uzs == exp_amt
            )

        domain_ok = sum(is_exact(parse_uzbek_utterance(r["text"], self.catalog), r) for r in rows)
        base_ok = sum(is_exact(parse_baseline_utterance(r["text"], self.catalog), r) for r in rows)
        self.assertGreater(domain_ok, base_ok)
        self.assertGreaterEqual(domain_ok, 135)


class TestBreakEvenEngine(unittest.TestCase):
    def test_grapes_hand_verified_spoilage_example(self):
        # 20 kg bought at 20,000 UZS/kg = 400,000 UZS
        batch = BatchState("uzum", initial_qty_kg=20.0, purchase_price_uzs=20000, market_ceiling_uzs=30000)
        batch.apply_event("sale", qty_kg=10.0, amount_uzs=250000)
        batch.apply_event("spoilage", qty_kg=3.0)

        snap = batch.snapshot(step=2, clearance_offer_uzs_per_kg=18000)
        self.assertAlmostEqual(snap.remaining_qty_kg, 7.0)
        self.assertAlmostEqual(snap.naive_remaining_qty_kg, 10.0)
        self.assertAlmostEqual(snap.deficit_uzs, 150000.0)
        self.assertAlmostEqual(snap.spoilage_loss_uzs, 60000.0)
        # Adjusted min break-even: 150,000 / 7 = 21,428.57 UZS/kg
        self.assertAlmostEqual(snap.min_breakeven_price_uzs, 21428.57, places=2)
        # Naive min break-even: 150,000 / 10 = 15,000.00 UZS/kg
        self.assertAlmostEqual(snap.naive_breakeven_price_uzs, 15000.0, places=2)
        # At 18,000 offer: adjusted flags risk, naive falsely thinks it is safe!
        self.assertTrue(snap.underpricing_risk_adjusted)
        self.assertFalse(snap.underpricing_risk_naive)

    def test_profitable_batch_sets_breakeven_to_zero(self):
        batch = BatchState("uzum", initial_qty_kg=10.0, purchase_price_uzs=20000, market_ceiling_uzs=30000)
        batch.apply_event("sale", qty_kg=8.0, amount_uzs=224000)
        snap = batch.snapshot(step=1)
        self.assertEqual(snap.status, "profitable")
        self.assertEqual(snap.deficit_uzs, 0.0)
        self.assertEqual(snap.net_profit_uzs, 24000.0)
        self.assertEqual(snap.min_breakeven_price_uzs, 0.0)

    def test_spoilage_switch_point_formula(self):
        # 20,000 purchase / 30,000 ceiling -> 33.33% exact switch-point
        self.assertAlmostEqual(spoilage_switch_point_pct(20000, 30000), 33.33, places=2)
        # 42,000 purchase / 60,000 ceiling -> 30.00% exact switch-point
        self.assertAlmostEqual(spoilage_switch_point_pct(42000, 60000), 30.00, places=2)

    def test_overselling_raises_value_error(self):
        batch = BatchState("olma", initial_qty_kg=5.0, purchase_price_uzs=12000, market_ceiling_uzs=18000)
        with self.assertRaises(ValueError):
            batch.apply_event("sale", qty_kg=6.0, amount_uzs=90000)


if __name__ == "__main__":
    unittest.main()

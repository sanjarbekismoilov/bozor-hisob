"""Verify 100% logic parity between Python core (src/bozor_hisob) and browser JS (docs/parser.js)."""

import csv
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bozor_hisob import BatchState, load_catalog, parse_uzbek_utterance  # noqa: E402


NODE_PARITY_SCRIPT = r"""
const fs = require("fs");
const path = require("path");
const root = process.argv[1];
const core = require(path.join(root, "docs", "parser.js"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));

const parsed = input.utterances.map((u) => {
  const r = core.parseUzbekUtterance(u.text, input.catalog);
  return {
    id: u.utterance_id,
    action: r.action,
    product: r.product,
    qty_kg: r.qty_kg,
    amount_uzs: r.amount_uzs,
    missing_fields: r.missing_fields
  };
});

const batches = input.batches.map((b) => core.computeBatchMetrics(b));
process.stdout.write(JSON.stringify({ parsed, batches }));
"""


@unittest.skipUnless(shutil.which("node"), "Node.js not available for JS parity check")
class TestJavaScriptPythonParity(unittest.TestCase):
    def test_all_150_utterances_and_24_batches_match_100_percent(self):
        catalog = load_catalog()
        with open(ROOT / "data" / "uzbek_utterances.csv", "r", encoding="utf-8") as fh:
            utterances = list(csv.DictReader(fh))
        with open(ROOT / "data" / "trading_day_scenarios.json", "r", encoding="utf-8") as fh:
            scenarios = json.load(fh)["scenarios"]

        py_batches_input = []
        py_snaps = []
        for sc in scenarios:
            b = BatchState(
                product_id=sc["product_id"],
                initial_qty_kg=float(sc["initial_qty_kg"]),
                purchase_price_uzs=float(sc["purchase_price_uzs"]),
                market_ceiling_uzs=float(sc["market_ceiling_uzs"]),
            )
            for ev in sc["events"]:
                b.apply_event(ev["action"], float(ev["qty_kg"]), float(ev.get("amount_uzs", 0.0)))
            py_batches_input.append(
                {
                    "initial_qty_kg": b.initial_qty_kg,
                    "purchase_price_uzs": b.purchase_price_uzs,
                    "market_ceiling_uzs": b.market_ceiling_uzs,
                    "restocked_qty_kg": b.restocked_qty_kg,
                    "restocked_cost_uzs": b.restocked_cost_uzs,
                    "sold_qty_kg": b.sold_qty_kg,
                    "revenue_uzs": b.revenue_uzs,
                    "spoiled_qty_kg": b.spoiled_qty_kg,
                }
            )
            py_snaps.append(b.snapshot(step=len(sc["events"])))

        payload = json.dumps({"catalog": catalog, "utterances": utterances, "batches": py_batches_input})
        proc = subprocess.run(
            ["node", "-e", NODE_PARITY_SCRIPT, str(ROOT)],
            input=payload,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=True,
        )
        js_out = json.loads(proc.stdout)

        # Check every single utterance (150/150)
        for u, js_r in zip(utterances, js_out["parsed"]):
            py_r = parse_uzbek_utterance(u["text"], catalog)
            self.assertEqual(js_r["action"], py_r.action, msg=f"Action mismatch on {u['utterance_id']}")
            self.assertEqual(js_r["product"], py_r.product, msg=f"Product mismatch on {u['utterance_id']}")
            self.assertEqual(js_r["amount_uzs"], py_r.amount_uzs, msg=f"Amount mismatch on {u['utterance_id']}")
            if py_r.qty_kg is None:
                self.assertIsNone(js_r["qty_kg"], msg=f"Qty mismatch on {u['utterance_id']}")
            else:
                self.assertAlmostEqual(js_r["qty_kg"], py_r.qty_kg, places=4, msg=f"Qty mismatch on {u['utterance_id']}")

        # Check every single scenario batch calculation (24/24)
        for sc, py_s, js_b in zip(scenarios, py_snaps, js_out["batches"]):
            sid = sc["scenario_id"]
            self.assertAlmostEqual(js_b["remaining_qty_kg"], py_s.remaining_qty_kg, places=4, msg=sid)
            self.assertAlmostEqual(js_b["deficit_uzs"], py_s.deficit_uzs, places=2, msg=sid)
            self.assertAlmostEqual(js_b["net_profit_uzs"], py_s.net_profit_uzs, places=2, msg=sid)
            self.assertAlmostEqual(js_b["spoilage_loss_uzs"], py_s.spoilage_loss_uzs, places=2, msg=sid)
            self.assertEqual(js_b["status"], py_s.status, msg=sid)
            if py_s.min_breakeven_price_uzs is None:
                self.assertIsNone(js_b["min_breakeven_price_uzs"], msg=sid)
            else:
                self.assertAlmostEqual(js_b["min_breakeven_price_uzs"], py_s.min_breakeven_price_uzs, places=2, msg=sid)


if __name__ == "__main__":
    unittest.main()

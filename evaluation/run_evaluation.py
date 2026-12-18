"""Reproducible evaluation runner for Bozor Hisob (H1 and H2).

Executes:
1. Uzbek utterance parsing benchmark (domain parser vs. simple regex baseline, n = 150)
   with 95% Wilson confidence intervals, paired McNemar's significance test (alpha = 0.05),
   latency profiling, and categorized error analysis.
2. Discrete interaction-step (tap count) comparison: voice + 1-tap confirmation vs. manual form.
3. Spoilage-adjusted break-even evaluation across 24 trading-day scenarios and exact
   spoilage switch-point curves for all 5 perishable products.
4. Generates clean 300-DPI charts in results/charts/ with bounding-box overlap checks.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bozor_hisob import (  # noqa: E402
    evaluate_trading_scenario,
    load_catalog,
    parse_baseline_utterance,
    parse_uzbek_utterance,
    spoilage_switch_point_pct,
)

RESULTS_DIR = ROOT / "results"
CHARTS_DIR = RESULTS_DIR / "charts"

# Unique visual palette for Bozor Hisob (Deep Indigo, Terracotta, Sage, Warm Slate)
C_INDIGO = "#23395B"
C_TERRA = "#B85334"
C_SAGE = "#2F6F4E"
C_SLATE = "#7D8A9C"
C_AMBER = "#B87A1E"
C_GRID = "#E6DFD6"
C_TEXT = "#1D2633"


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Return 95% Wilson score confidence interval (percentage 0..100)."""
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z / denom) * math.sqrt((p * (1.0 - p) / total) + (z * z) / (4.0 * total * total))
    return round(max(0.0, center - margin) * 100.0, 2), round(min(1.0, center + margin) * 100.0, 2)


def mcnemar_exact(domain_only: int, baseline_only: int) -> Dict[str, float]:
    """Compute exact two-sided McNemar binomial p-value and continuity-corrected chi2."""
    discordant = domain_only + baseline_only
    if discordant == 0:
        return {"discordant_pairs": 0, "chi2_cc": 0.0, "p_value_exact": 1.0}
    chi2_cc = ((abs(domain_only - baseline_only) - 1.0) ** 2) / discordant
    p_val = float(binomtest(domain_only, discordant, 0.5, alternative="two-sided").pvalue)
    return {
        "discordant_pairs": discordant,
        "chi2_cc": round(chi2_cc, 4),
        "p_value_exact": p_val,
    }


def is_exact_match(res, row: dict) -> bool:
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


def evaluate_subset(rows: List[dict], catalog: List[dict], label: str) -> Tuple[dict, List[dict]]:
    n = len(rows)
    d_exact = b_exact = 0
    d_intent = b_intent = 0
    d_prod = b_prod = 0
    d_qty = b_qty = 0
    d_amt = b_amt = 0
    valid_n = 0
    priced_n = 0

    both_ok = dom_only = base_only = both_err = 0
    errors: List[dict] = []

    for row in rows:
        exp_action = row["expected_action"]
        exp_prod = row["expected_product"] or None
        exp_qty = float(row["expected_qty_kg"]) if row["expected_qty_kg"] else None
        exp_amt = int(row["expected_amount_uzs"])

        rd = parse_uzbek_utterance(row["text"], catalog)
        rb = parse_baseline_utterance(row["text"], catalog)

        ok_d = is_exact_match(rd, row)
        ok_b = is_exact_match(rb, row)
        d_exact += int(ok_d)
        b_exact += int(ok_b)

        if ok_d and ok_b:
            both_ok += 1
        elif ok_d and not ok_b:
            dom_only += 1
        elif not ok_d and ok_b:
            base_only += 1
        else:
            both_err += 1

        d_intent += int(rd.action == exp_action)
        b_intent += int(rb.action == exp_action)

        if exp_action != "invalid":
            valid_n += 1
            d_prod += int(rd.product == exp_prod)
            b_prod += int(rb.product == exp_prod)
            d_qty += int(rd.qty_kg is not None and exp_qty is not None and abs(rd.qty_kg - exp_qty) < 1e-4)
            b_qty += int(rb.qty_kg is not None and exp_qty is not None and abs(rb.qty_kg - exp_qty) < 1e-4)

        if exp_action in ("sale", "restock"):
            priced_n += 1
            d_amt += int(rd.amount_uzs == exp_amt)
            b_amt += int(rb.amount_uzs == exp_amt)

        if not ok_d:
            errors.append(
                {
                    "utterance_id": row["utterance_id"],
                    "tier": row["tier"],
                    "text": row["text"],
                    "expected_action": exp_action,
                    "predicted_action": rd.action,
                    "expected_product": exp_prod or "",
                    "predicted_product": rd.product or "",
                    "expected_qty_kg": exp_qty if exp_qty is not None else "",
                    "predicted_qty_kg": rd.qty_kg if rd.qty_kg is not None else "",
                    "expected_amount_uzs": exp_amt,
                    "predicted_amount_uzs": rd.amount_uzs,
                    "missing_fields": ";".join(rd.missing_fields),
                    "notes": row["notes"],
                }
            )

    d_ci_lo, d_ci_hi = wilson_ci(d_exact, n)
    b_ci_lo, b_ci_hi = wilson_ci(b_exact, n)
    mcn = mcnemar_exact(dom_only, base_only)

    summary = {
        "subset": label,
        "n": n,
        "domain_exact_count": d_exact,
        "domain_exact_pct": round(d_exact / n * 100.0, 2),
        "domain_ci95_low": d_ci_lo,
        "domain_ci95_high": d_ci_hi,
        "baseline_exact_count": b_exact,
        "baseline_exact_pct": round(b_exact / n * 100.0, 2),
        "baseline_ci95_low": b_ci_lo,
        "baseline_ci95_high": b_ci_hi,
        "gain_pp": round((d_exact - b_exact) / n * 100.0, 2),
        "domain_intent_pct": round(d_intent / n * 100.0, 2),
        "baseline_intent_pct": round(b_intent / n * 100.0, 2),
        "domain_product_pct": round(d_prod / valid_n * 100.0, 2) if valid_n else 0.0,
        "baseline_product_pct": round(b_prod / valid_n * 100.0, 2) if valid_n else 0.0,
        "domain_qty_pct": round(d_qty / valid_n * 100.0, 2) if valid_n else 0.0,
        "baseline_qty_pct": round(b_qty / valid_n * 100.0, 2) if valid_n else 0.0,
        "domain_amount_pct": round(d_amt / priced_n * 100.0, 2) if priced_n else 0.0,
        "baseline_amount_pct": round(b_amt / priced_n * 100.0, 2) if priced_n else 0.0,
        "paired_both_correct": both_ok,
        "paired_domain_only": dom_only,
        "paired_baseline_only": base_only,
        "paired_both_wrong": both_err,
        "mcnemar_chi2_cc": mcn["chi2_cc"],
        "mcnemar_p_value": mcn["p_value_exact"],
        "significant_alpha_0_05": mcn["p_value_exact"] < 0.05,
    }
    return summary, errors


def profile_latency(rows: List[dict], catalog: List[dict], repeats: int = 100) -> Dict[str, dict]:
    dom_times_ms: List[float] = []
    base_times_ms: List[float] = []

    for _ in range(repeats):
        for r in rows:
            t0 = time.perf_counter()
            parse_uzbek_utterance(r["text"], catalog)
            dom_times_ms.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            parse_baseline_utterance(r["text"], catalog)
            base_times_ms.append((time.perf_counter() - t1) * 1000.0)

    def stats(arr: List[float]) -> dict:
        s = sorted(arr)
        return {
            "samples": len(s),
            "mean_ms": round(statistics.mean(s), 4),
            "p50_ms": round(float(np.percentile(s, 50)), 4),
            "p95_ms": round(float(np.percentile(s, 95)), 4),
            "max_ms": round(max(s), 4),
        }

    return {"domain_parser": stats(dom_times_ms), "baseline_parser": stats(base_times_ms)}


def compute_interaction_effort(overall_exact_rate: float, noisy_exact_rate: float) -> List[dict]:
    """Compare discrete screen taps / user actions per logged transaction."""
    # Voice + 1-Tap Confirm = 2 steps (1: Tap Mic, 2: Tap Confirm & Save)
    # Voice + 1-Field Edit + Confirm = 4 steps (1: Tap Mic, 2: Focus field, 3: Correct value, 4: Tap Confirm)
    # Manual Form Sale = 6 steps (1: Open Manual Tab, 2: Action, 3: Product, 4: Weight, 5: Price, 6: Save)
    # Manual Form Spoilage = 5 steps (1: Open Manual Tab, 2: Action, 3: Product, 4: Weight, 5: Save)
    exp_overall = round(overall_exact_rate * 2.0 + (1.0 - overall_exact_rate) * 4.0, 2)
    exp_noisy = round(noisy_exact_rate * 2.0 + (1.0 - noisy_exact_rate) * 4.0, 2)

    return [
        {
            "transaction_type": "sale",
            "voice_one_tap_steps": 2,
            "voice_edit_one_field_steps": 4,
            "voice_expected_overall_steps": exp_overall,
            "voice_expected_noisy_steps": exp_noisy,
            "manual_form_steps": 6,
            "reduction_one_tap_pct": round((1.0 - 2.0 / 6.0) * 100.0, 1),
            "reduction_expected_overall_pct": round((1.0 - exp_overall / 6.0) * 100.0, 1),
            "reduction_expected_noisy_pct": round((1.0 - exp_noisy / 6.0) * 100.0, 1),
        },
        {
            "transaction_type": "spoilage",
            "voice_one_tap_steps": 2,
            "voice_edit_one_field_steps": 4,
            "voice_expected_overall_steps": exp_overall,
            "voice_expected_noisy_steps": exp_noisy,
            "manual_form_steps": 5,
            "reduction_one_tap_pct": round((1.0 - 2.0 / 5.0) * 100.0, 1),
            "reduction_expected_overall_pct": round((1.0 - exp_overall / 5.0) * 100.0, 1),
            "reduction_expected_noisy_pct": round((1.0 - exp_noisy / 5.0) * 100.0, 1),
        },
    ]


def check_figure_overlaps(fig: plt.Figure, chart_name: str) -> None:
    """Verify no text boxes clip outside the canvas or overlap each other."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fig_bbox = fig.get_window_extent(renderer=renderer)
    text_boxes = []

    for ax in fig.axes:
        for txt in ax.texts:
            if not txt.get_visible() or not txt.get_text().strip():
                continue
            bb = txt.get_window_extent(renderer=renderer)
            if bb.x0 < fig_bbox.x0 - 2 or bb.x1 > fig_bbox.x1 + 2 or bb.y0 < fig_bbox.y0 - 2 or bb.y1 > fig_bbox.y1 + 2:
                raise RuntimeError(f"[{chart_name}] Text clipped outside canvas: {txt.get_text()!r}")
            text_boxes.append((txt.get_text(), bb))

    for i in range(len(text_boxes)):
        for j in range(i + 1, len(text_boxes)):
            t1, b1 = text_boxes[i]
            t2, b2 = text_boxes[j]
            if b1.overlaps(b2):
                raise RuntimeError(f"[{chart_name}] Overlapping text labels: {t1!r} and {t2!r}")


def build_charts(
    tier_rows: List[dict],
    interaction_rows: List[dict],
    catalog: List[dict],
) -> List[str]:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#B8AEA2",
            "axes.linewidth": 0.9,
            "xtick.color": C_TEXT,
            "ytick.color": C_TEXT,
            "text.color": C_TEXT,
        }
    )
    saved: List[str] = []

    # --- Chart 1: Parser Exact-Match Accuracy by Tier (with 95% Wilson CI) ---
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    labels_map = {
        "clean_latin": "Clean Latin\n(n = 50)",
        "cyrillic_and_colloquial": "Cyrillic & Spoken\n(n = 50)",
        "simulated_asr_noise": "Simulated ASR Noise\n(n = 50)",
        "overall": "Overall Corpus\n(n = 150)",
    }
    x = np.arange(len(tier_rows))
    width = 0.35

    dom_vals = [r["domain_exact_pct"] for r in tier_rows]
    dom_err_lo = [r["domain_exact_pct"] - r["domain_ci95_low"] for r in tier_rows]
    dom_err_hi = [r["domain_ci95_high"] - r["domain_exact_pct"] for r in tier_rows]

    base_vals = [r["baseline_exact_pct"] for r in tier_rows]
    base_err_lo = [r["baseline_exact_pct"] - r["baseline_ci95_low"] for r in tier_rows]
    base_err_hi = [r["baseline_ci95_high"] - r["baseline_exact_pct"] for r in tier_rows]

    b1 = ax.bar(
        x - width / 2,
        dom_vals,
        width,
        yerr=[dom_err_lo, dom_err_hi],
        capsize=4,
        color=C_INDIGO,
        edgecolor="#16253C",
        linewidth=0.8,
        error_kw={"ecolor": "#16253C", "elinewidth": 1.1},
        label="Uzbek Domain Parser",
    )
    b2 = ax.bar(
        x + width / 2,
        base_vals,
        width,
        yerr=[base_err_lo, base_err_hi],
        capsize=4,
        color=C_TERRA,
        edgecolor="#7A321B",
        linewidth=0.8,
        error_kw={"ecolor": "#7A321B", "elinewidth": 1.1},
        label="Keyword/Regex Baseline",
    )

    for rect, val, hi in zip(b1, dom_vals, dom_err_hi):
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            min(111.5, val + hi + 2.2),
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=C_INDIGO,
        )
    for rect, val, hi in zip(b2, base_vals, base_err_hi):
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            min(111.5, val + hi + 2.2),
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=C_TERRA,
        )

    ax.set_ylabel("Exact Transaction Match Rate (%)", fontsize=10, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([labels_map[r["subset"]] for r in tier_rows], fontsize=9.5)
    ax.set_ylim(0, 118)
    ax.yaxis.grid(True, linestyle="--", color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=2, frameon=False, fontsize=9.5)
    fig.tight_layout()
    check_figure_overlaps(fig, "fig_parser_accuracy_by_tier")
    p1 = CHARTS_DIR / "fig_parser_accuracy_by_tier.png"
    fig.savefig(p1, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    saved.append(str(p1))

    # --- Chart 2: Interaction Effort (Discrete Steps per Transaction) ---
    fig, ax = plt.subplots(figsize=(7.8, 4.3))
    tx_labels = ["Sale Transaction", "Spoilage Write-Off"]
    x2 = np.arange(len(tx_labels))
    w2 = 0.24

    v_one = [r["voice_one_tap_steps"] for r in interaction_rows]
    v_exp = [r["voice_expected_overall_steps"] for r in interaction_rows]
    man = [r["manual_form_steps"] for r in interaction_rows]

    bars_a = ax.bar(x2 - w2, v_one, w2, color=C_SAGE, label="Voice + 1-Tap Confirm")
    bars_b = ax.bar(x2, v_exp, w2, color=C_INDIGO, label="Voice Expected (93.3% Exact Match)")
    bars_c = ax.bar(x2 + w2, man, w2, color=C_TERRA, label="Manual Entry Form")

    for bars, col in ((bars_a, C_SAGE), (bars_b, C_INDIGO), (bars_c, C_TERRA)):
        for rect in bars:
            val = rect.get_height()
            ax.text(
                rect.get_x() + rect.get_width() / 2,
                val + 0.16,
                f"{val:.2f}" if val % 1 else f"{int(val)}",
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
                color=col,
            )

    ax.set_ylabel("Discrete User Actions per Entry (taps/inputs)", fontsize=9.8, fontweight="bold")
    ax.set_xticks(x2)
    ax.set_xticklabels(tx_labels, fontsize=10)
    ax.set_ylim(0, 7.2)
    ax.yaxis.grid(True, linestyle="--", color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2, frameon=False, fontsize=9)
    fig.tight_layout()
    check_figure_overlaps(fig, "fig_interaction_steps")
    p2 = CHARTS_DIR / "fig_interaction_steps.png"
    fig.savefig(p2, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    saved.append(str(p2))

    # --- Chart 3: Spoilage-Adjusted Break-Even Price Curve & Switch-Point (Grapes, Apples, Raisins) ---
    fig, ax = plt.subplots(figsize=(8.6, 4.7))
    spoil_pct = np.linspace(0, 45, 200)

    focus_ids = [
        ("uzum", "Grapes (Buy 20k, Ceiling 30k)", C_INDIGO),
        ("mayiz", "Raisins (Buy 42k, Ceiling 60k)", C_TERRA),
        ("olma", "Apples (Buy 12k, Ceiling 18k)", C_SAGE),
    ]
    cat_map = {p["id"]: p for p in catalog}

    for pid, label, col in focus_ids:
        prod = cat_map[pid]
        p_buy = prod["default_purchase_price_uzs"] / 1000.0  # in thousand UZS/kg
        p_ceil = prod["default_market_ceiling_uzs"] / 1000.0
        s_star = spoilage_switch_point_pct(prod["default_purchase_price_uzs"], prod["default_market_ceiling_uzs"])
        be_curve = p_buy / (1.0 - spoil_pct / 100.0)

        ax.plot(spoil_pct, be_curve, color=col, linewidth=2.2, label=label)
        ax.axhline(p_ceil, color=col, linestyle="--", linewidth=1.0, alpha=0.65)
        ax.scatter([s_star], [p_ceil], color=col, s=55, zorder=5, edgecolor="#FFFFFF", linewidth=1.0)
        y_offset = 2.6 if pid != "uzum" else 3.2
        x_offset = -5.5 if pid == "mayiz" else -1.0
        ax.annotate(
            f"s* = {s_star:.1f}%",
            xy=(s_star, p_ceil),
            xytext=(s_star + x_offset, p_ceil + y_offset),
            fontsize=8.5,
            fontweight="bold",
            color=col,
        )

    ax.set_xlabel("Daily Batch Spoilage Share (%)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Minimum Break-Even Price (thousand UZS / kg)", fontsize=10, fontweight="bold")
    ax.set_xlim(0, 46)
    ax.set_ylim(10, 82)
    ax.grid(True, linestyle="--", color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.8)
    fig.tight_layout()
    check_figure_overlaps(fig, "fig_spoilage_breakeven_curve")
    p3 = CHARTS_DIR / "fig_spoilage_breakeven_curve.png"
    fig.savefig(p3, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    saved.append(str(p3))

    return saved


def write_csv(path: Path, rows: List[dict]) -> None:
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    catalog = load_catalog()

    with open(ROOT / "data" / "uzbek_utterances.csv", "r", encoding="utf-8") as fh:
        utterances = list(csv.DictReader(fh))

    tier_summaries: List[dict] = []
    all_errors: List[dict] = []
    for tier in ("clean_latin", "cyrillic_and_colloquial", "simulated_asr_noise"):
        sub = [r for r in utterances if r["tier"] == tier]
        s, errs = evaluate_subset(sub, catalog, tier)
        tier_summaries.append(s)
        all_errors.extend(errs)

    overall_summary, _ = evaluate_subset(utterances, catalog, "overall")
    tier_summaries.append(overall_summary)

    latency = profile_latency(utterances, catalog, repeats=100)

    overall_rate = overall_summary["domain_exact_count"] / overall_summary["n"]
    noisy_row = next(r for r in tier_summaries if r["subset"] == "simulated_asr_noise")
    noisy_rate = noisy_row["domain_exact_count"] / noisy_row["n"]
    interaction_rows = compute_interaction_effort(overall_rate, noisy_rate)

    # Experiment 3: 24 Trading-Day Scenarios (H2)
    with open(ROOT / "data" / "trading_day_scenarios.json", "r", encoding="utf-8") as fh:
        scenarios = json.load(fh)["scenarios"]

    scenario_rows: List[dict] = []
    for sc in scenarios:
        res = evaluate_trading_scenario(sc)
        row = {k: v for k, v in res.items() if k != "snapshots"}
        scenario_rows.append(row)

    # Switch-point reference table across all 5 products
    switch_rows: List[dict] = []
    for prod in catalog:
        p_buy = prod["default_purchase_price_uzs"]
        p_ceil = prod["default_market_ceiling_uzs"]
        s_star = spoilage_switch_point_pct(p_buy, p_ceil)
        row = {
            "product_id": prod["id"],
            "name_en": prod["name_en"],
            "purchase_price_uzs": p_buy,
            "market_ceiling_uzs": p_ceil,
            "switch_point_pct": s_star,
        }
        for sp in (0, 10, 20, 30, 35, 40):
            row[f"be_price_at_{sp}pct_uzs"] = round(p_buy / (1.0 - sp / 100.0), 2)
        switch_rows.append(row)

    # H2 aggregate metrics
    spoiled_deficit_gaps = [
        r["final_price_gap_uzs"]
        for r in scenario_rows
        if r["final_spoilage_pct"] > 0 and r["final_deficit_uzs"] > 0 and r["final_price_gap_uzs"] is not None
    ]
    lead_steps_list = [r["early_warning_lead_steps"] for r in scenario_rows if r["early_warning_lead_steps"] is not None]
    adj_flagged = sum(1 for r in scenario_rows if r["underpricing_flagged_adjusted"])
    naive_flagged = sum(1 for r in scenario_rows if r["underpricing_flagged_naive"])
    ceil_adj = sum(1 for r in scenario_rows if r["ceiling_breached_adjusted"])
    ceil_naive = sum(1 for r in scenario_rows if r["ceiling_breached_naive"])

    h2_summary = {
        "scenario_count": len(scenario_rows),
        "underpricing_flagged_adjusted": adj_flagged,
        "underpricing_flagged_naive": naive_flagged,
        "underpricing_flagged_adjusted_ci95": list(wilson_ci(adj_flagged, len(scenario_rows))),
        "ceiling_breached_adjusted": ceil_adj,
        "ceiling_breached_naive": ceil_naive,
        "price_gap_uzs_min": round(min(spoiled_deficit_gaps), 2) if spoiled_deficit_gaps else 0.0,
        "price_gap_uzs_median": round(statistics.median(spoiled_deficit_gaps), 2) if spoiled_deficit_gaps else 0.0,
        "price_gap_uzs_max": round(max(spoiled_deficit_gaps), 2) if spoiled_deficit_gaps else 0.0,
        "early_warning_lead_steps_min": min(lead_steps_list) if lead_steps_list else 0,
        "early_warning_lead_steps_median": round(statistics.median(lead_steps_list), 2) if lead_steps_list else 0.0,
        "early_warning_lead_steps_max": max(lead_steps_list) if lead_steps_list else 0,
    }

    # Save CSV artifacts
    write_csv(RESULTS_DIR / "parser_comparison_by_tier.csv", tier_summaries)
    write_csv(RESULTS_DIR / "parser_error_analysis.csv", all_errors)
    write_csv(RESULTS_DIR / "interaction_effort.csv", interaction_rows)
    write_csv(RESULTS_DIR / "breakeven_scenarios.csv", scenario_rows)
    write_csv(RESULTS_DIR / "spoilage_switch_points.csv", switch_rows)

    # Generate 300-DPI charts
    charts = build_charts(tier_summaries, interaction_rows, catalog)

    # Save master JSON summary
    master = {
        "generated_at": "2026-12-18",
        "h1_parser_benchmark": {
            "by_tier": tier_summaries,
            "error_count": len(all_errors),
            "latency_ms": latency,
        },
        "h1_interaction_effort": interaction_rows,
        "h2_breakeven_simulation": h2_summary,
        "h2_switch_points": switch_rows,
        "charts": [Path(c).name for c in charts],
    }
    with open(RESULTS_DIR / "evaluation_summary.json", "w", encoding="utf-8") as fh:
        json.dump(master, fh, indent=2, ensure_ascii=False)

    print("=== BOZOR HISOB EVALUATION COMPLETE ===")
    print(f"H1 Overall Exact Match: Domain={overall_summary['domain_exact_count']}/150 ({overall_summary['domain_exact_pct']}%, 95% CI [{overall_summary['domain_ci95_low']}, {overall_summary['domain_ci95_high']}])")
    print(f"H1 Baseline Exact Match: Baseline={overall_summary['baseline_exact_count']}/150 ({overall_summary['baseline_exact_pct']}%, 95% CI [{overall_summary['baseline_ci95_low']}, {overall_summary['baseline_ci95_high']}])")
    print(f"H1 Paired McNemar: domain_only={overall_summary['paired_domain_only']}, baseline_only={overall_summary['paired_baseline_only']}, p={overall_summary['mcnemar_p_value']:.3e}")
    print(f"H1 Latency (domain): p50={latency['domain_parser']['p50_ms']} ms, p95={latency['domain_parser']['p95_ms']} ms")
    print(f"H1 Interaction Steps (Sale): Voice 1-tap=2, Voice expected={interaction_rows[0]['voice_expected_overall_steps']} vs Manual=6 (-{interaction_rows[0]['reduction_expected_overall_pct']}%)")
    print(f"H2 Underpricing Risk Flagged: Adjusted={adj_flagged}/24 vs Naive={naive_flagged}/24; Ceiling Breached: Adjusted={ceil_adj}/24 vs Naive={ceil_naive}/24")
    print(f"H2 Hidden Break-Even Price Gap (UZS/kg): min={h2_summary['price_gap_uzs_min']}, median={h2_summary['price_gap_uzs_median']}, max={h2_summary['price_gap_uzs_max']}")
    print("Charts saved:", master["charts"])


if __name__ == "__main__":
    main()

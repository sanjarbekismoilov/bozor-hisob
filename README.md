# Bozor Hisob

A lightweight, mobile-first web application (PWA) with Uzbek voice input and rule-based text parsing for daily inventory, negotiated-price sales, spoilage, and real-time break-even tracking in small perishable-goods retail.

**Live Mobile Web App (GitHub Pages):** `https://sanjarbekismoilov.github.io/bozor-hisob/` *(published from branch `main` -> `/docs`; browser self-tests at `https://sanjarbekismoilov.github.io/bozor-hisob/tests.html`)*

## How the Spoilage-Adjusted Break-Even Works (Quick Example)

Suppose a vendor buys **20 kg of grapes** in the morning at **20,000 UZS/kg** (`400,000 UZS` invested). By midday, **10 kg** are sold for **250,000 UZS** (`150,000 UZS` still left to recover) and **3 kg spoil**:

- **Ignoring spoilage (naive):** `150,000 / 10 kg = 15,000 UZS/kg` (falsely makes an `18,000 UZS/kg` clearance offer look safe).
- **Bozor Hisob (spoilage-adjusted):** `150,000 / 7 kg = 21,429 UZS/kg` (immediately flags that selling below `21,429 UZS/kg` locks in a daily loss).
- **Exact spoilage switch-point (`s*`):** At a `30,000 UZS/kg` market ceiling, `s* = (1 - 20,000 / 30,000) * 100% = 33.33%`. Once spoilage exceeds `33.33%`, breaking even becomes impossible even at maximum market price.

## Project Overview

Small produce vendors at open-air markets in Uzbekistan typically operate with only a smartphone, trade at negotiated per-customer prices, and experience daily stock spoilage. Commercial POS and accounting packages are costly and impractical during hands-busy market sales.

**Bozor Hisob** addresses this gap with a zero-cost, browser-based mobile web app and a reproducible Python evaluation suite:

1. **Uzbek Voice Input + One-Tap Confirmation (`docs/`):** Uses browser-based Uzbek speech recognition (`Web Speech API`, locale `uz-UZ`) paired with a transparent, rule-based Uzbek utterance parser (supporting Latin and Cyrillic text normalization, spoken Uzbek numerals, weight/currency units, self-correction via `emas`, and fuzzy product matching), an editable 1-tap confirmation card, manual entry fallback, daily CSV/JSON export, and a bilingual `UZ` / `EN` interface toggle.
2. **Real-Time Spoilage-Adjusted Break-Even Engine:** Tracks 3 to 5 perishable daily batches (grapes, raisins, apples, pomegranates, cherries), updates remaining stock after every sale or spoilage write-off, and recalculates the minimum break-even price per remaining kilogram in Uzbek som (UZS) along with the exact spoilage switch-point (`s*`).
3. **Reproducible Evaluation Suite (`evaluation/`, `results/`):** Benchmarks the domain-specific Uzbek parser against a simple keyword/regex baseline on a curated 150-utterance Uzbek market corpus, verifies 100% parity between browser JS and Python, compares discrete user taps (voice vs. manual form), and simulates 24 trading-day scenarios.

## Repository Structure

```text
bozor-hisob/
├── docs/                             # Static Mobile Web App (PWA, GitHub Pages root)
│   ├── index.html                    # Main bilingual UZ/EN smartphone interface
│   ├── styles.css                    # Mobile-first high-contrast market UI styles
│   ├── parser.js                     # Client-side Uzbek parser & break-even engine (1:1 parity with Python)
│   ├── app.js                        # Web Speech API (uz-UZ), confirmation card, LocalStorage, CSV/JSON export
│   ├── manifest.json                 # PWA manifest
│   ├── sw.js                         # Offline shell service worker
│   └── tests.html                    # In-browser client self-tests (9/9 PASS)
├── data/
│   ├── products_catalog.json         # 5 perishable market products with UZ/EN labels & aliases
│   ├── uzbek_utterances.csv          # 150 stratified Uzbek market test utterances (synthetic corpus)
│   └── trading_day_scenarios.json    # 24 controlled daily trading scenarios (0%–40% spoilage)
├── src/
│   └── bozor_hisob/
│       ├── __init__.py
│       ├── uzbek_parser.py           # Rule-based Uzbek utterance parser
│       ├── baseline_parser.py        # Simple keyword/regex baseline parser for H1 comparison
│       └── breakeven.py              # Spoilage-adjusted ledger & switch-point engine for H2
├── evaluation/
│   └── run_evaluation.py             # End-to-end statistical benchmark and 300-DPI chart generator
├── results/
│   ├── evaluation_summary.json       # Complete machine-readable results summary
│   ├── parser_comparison_by_tier.csv # Accuracy + 95% Wilson CI + McNemar p-values by tier
│   ├── parser_error_analysis.csv     # Breakdown of all 10 hard unresolved ASR/ambiguity cases
│   ├── interaction_effort.csv        # Discrete screen-tap comparison (voice vs. manual form)
│   ├── breakeven_scenarios.csv       # Per-scenario H2 comparison (adjusted vs. naive)
│   ├── spoilage_switch_points.csv    # Exact theoretical spoilage thresholds per product
│   └── charts/                       # 300-DPI PNG figures for reporting
├── tests/
│   ├── test_core.py                  # Core datasets, parser, and break-even unit tests
│   ├── test_js_parity.py             # 150-utterance & 24-batch JS-vs-Python parity check via Node.js
│   └── test_evaluation.py            # Verification of saved statistical outputs and charts
└── notes/                            # Decisions, scope assumptions, experiment setup, validation log
```

## Key Executed Results

- **H1 Parsing Accuracy (`n = 150`):** Domain Uzbek parser achieved **140/150 (93.33%, 95% Wilson CI [88.16%, 96.34%])** exact full-transaction match vs. **53/150 (35.33%, [28.14%, 43.26%])** for the baseline regex parser (paired exact McNemar `p = 1.292e-26`, `alpha = 0.05`), with local parsing latency `p50 = 0.0247 ms` and `p95 = 0.0484 ms`.
- **H1 Interaction Effort:** Voice input + one-tap confirmation requires **2 steps** (**2.13 expected steps** accounting for edits on the observed error rate) compared to **6 steps** for manual sale entry (**-64.5%**) and **5 steps** for manual spoilage entry (**-57.4%**).
- **H2 Spoilage Break-Even (`n = 24` scenarios):** Spoilage-adjusted tracking flagged underpricing risks in **16/24 scenarios** (vs. **0/24** naive) and market-ceiling breaches in **8/24 scenarios** (vs. **0/24** naive), preventing a median hidden break-even pricing error of **10,821.43 UZS/kg** (range `1,402.78` to `42,358.98 UZS/kg`).

## How to Run Locally

```bash
# 1. Run all unit, evaluation, and JS-Python parity tests
python -m unittest discover -s tests -v

# 2. Re-run the full evaluation benchmark and regenerate CSVs/JSON/charts
python evaluation/run_evaluation.py

# 3. Preview the mobile web app locally (open http://localhost:8000 in Chrome)
python -m http.server 8000 --directory docs
```

## Author

Sanjarbek Ismoilov — Bachelor Thesis Prototype (`42484 Information Systems`, Riga Nordic University).

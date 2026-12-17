# Bozor Hisob

A lightweight, mobile-first web application with Uzbek voice input and rule-based text parsing for daily inventory, negotiated-price sales, spoilage, and real-time break-even tracking in small perishable-goods retail.

## Project Overview

Small produce vendors at open-air markets in Uzbekistan typically operate with only a smartphone, trade at negotiated per-customer prices, and experience daily stock spoilage. Commercial POS and accounting packages are costly and cumbersome during hands-busy market sales.

**Bozor Hisob** addresses this gap with a zero-cost, browser-based mobile web app (hosted on GitHub Pages) and a reproducible Python evaluation suite:

1. **Uzbek Voice Input + One-Tap Confirmation:** Uses browser-based Uzbek speech recognition (`Web Speech API`, locale `uz-UZ`) paired with a transparent, rule-based Uzbek utterance parser (supporting Latin and Cyrillic text normalization, spoken Uzbek numerals, weight/currency units, and fuzzy product matching) plus an editable confirmation card and manual entry fallback.
2. **Real-Time Spoilage-Adjusted Break-Even Engine:** Tracks 3 to 5 perishable daily batches (such as grapes, raisins, apples, pomegranates, and cherries), updates remaining stock after every sale or spoilage write-off, and recalculates the minimum break-even price per remaining kilogram in Uzbek som (UZS).
3. **Reproducible Evaluation Suite:** Benchmarks the domain-specific Uzbek parser against a simple keyword/regex baseline on a curated 150-utterance Uzbek market corpus (clean Latin, Cyrillic/colloquial, and simulated speech-recognition errors), measures screen-tap effort (voice vs. manual entry), and simulates 24 trading-day scenarios to quantify spoilage break-even switch-points.

## Repository Structure

```text
bozor-hisob/
├── data/
│   ├── products_catalog.json         # 5 perishable market products with UZ/EN labels & aliases
│   ├── uzbek_utterances.csv          # 150 stratified Uzbek market test utterances (synthetic corpus)
│   └── trading_day_scenarios.json    # 24 controlled daily trading scenarios (0%–40% spoilage)
├── src/
│   └── bozor_hisob/
│       ├── __init__.py
│       ├── uzbek_parser.py           # Rule-based Uzbek utterance parser (Latin/Cyrillic, numerals, fuzzy match)
│       ├── baseline_parser.py        # Simple keyword/regex baseline parser for controlled comparison
│       └── breakeven.py              # Spoilage-adjusted ledger & dynamic break-even switch-point engine
├── tests/
│   └── test_core.py                  # Automated unit tests for corpus, parsers, and break-even math
├── notes/
│   ├── decisions.md                  # Engineering and design decision log
│   ├── scope_assumption.md           # Explicit in-scope vs. out-of-scope boundaries
│   ├── experiment_setup.md           # Evaluation protocol and statistical plan
│   └── citations_needed.md           # Literature references list for theoretical background
└── README.md
```

*(Upcoming Wave 2 will add the mobile web PWA in `docs/`, interactive tap-count verification, evaluation runner, and saved benchmark outputs in `results/`.)*

## Running Tests Locally

Requires Python 3.10+ (standard library only for the core engine and tests).

```bash
python -m unittest discover -s tests -v
```

## Author

Sanjarbek Ismoilov — Bachelor Thesis Prototype (`42484 Information Systems`, Riga Nordic University).

# Experiment Setup & Statistical Validation Plan

## Research Hypotheses Under Test
- **H1:** Using Uzbek voice input with a domain-specific rule-based parser and one-tap confirmation reduces the number of manual input steps per transaction compared to manual form entry, while achieving statistically significantly higher transaction extraction accuracy than a simple keyword/regex baseline (alpha = 0.05) across clean and noisy Uzbek market phrases without external LLM APIs.
- **H2:** Subtracting logged spoilage from remaining stock in a real-time break-even calculation identifies underpricing risks earlier than basic revenue tracking and determines the exact spoilage threshold at which the minimum break-even price per remaining kilogram exceeds a target market price.

## Experiment 1: Uzbek Utterance Parsing Benchmark (H1)
- **Dataset:** `data/uzbek_utterances.csv` (`n = 150` stratified utterances):
  - `clean_latin` (`n = 50`): standard Latin Uzbek phrases with digits.
  - `cyrillic_and_colloquial` (`n = 50`): Cyrillic script, spoken Uzbek numerals (`bir yarim`, `qirq besh ming`, `besh yuz gramm`), and market colloquial verbs.
  - `simulated_asr_noise` (`n = 50`): realistic speech-recognition errors (missing apostrophes, vowel/consonant typos in produce names, split numbers, filler words).
- **Action Distribution:** `sale` (`n = 90`), `spoilage` (`n = 36`), `restock` (`n = 12`), `invalid` (`n = 12`).
- **Models Compared:**
  1. `baseline_parser.py` (exact Latin keyword + digit regex baseline).
  2. `uzbek_parser.py` (Cyrillic-to-Latin transliteration + spoken Uzbek numeral conversion + unit normalization + Levenshtein fuzzy product matching + chatter rejection).
- **Metrics:** Intent Accuracy, Product Accuracy, Quantity Accuracy, Amount Accuracy, Exact Full-Transaction Match Rate, and client/local parsing latency (median p50 and p95 in ms).
- **Statistical Rigor:** 95% Wilson score confidence intervals for proportions and paired exact/continuity-corrected McNemar's test (alpha = 0.05) on the 2x2 paired correctness table.

## Experiment 2: Interaction Effort Comparison (H1)
- Count exact discrete user actions (taps / field selections / numeric entries) required in the mobile web interface to log a sale and a spoilage write-off via:
  1. Voice input + one-tap confirmation (`2 taps`: Mic button -> Confirm button; or `3–4 taps` if editing one field),
  2. Manual form entry (open form -> select action -> select product -> enter weight -> enter price -> submit).

## Experiment 3: Spoilage-Adjusted Break-Even Trading-Day Simulation (H2)
- **Dataset:** `data/trading_day_scenarios.json` (`n = 24` controlled scenarios across 5 produce items, spoilage shares 0% to 40%, fluctuating negotiated buyer prices, and product-specific market ceiling prices).
- **Comparison:** Spoilage-adjusted dynamic break-even price (`deficit / (initial_kg - sold_kg - spoiled_kg)`) vs. naive gross-revenue break-even price (`deficit / (initial_kg - sold_kg)`).
- **Metrics:**
  - Exact spoilage switch-point percentage (`s*`) at which minimum break-even price crosses the market ceiling price,
  - Underpricing risk detection rate and lead time (number of transactions earlier than naive tracking),
  - End-of-day pricing error prevented (UZS/kg gap between naive and spoilage-adjusted break-even price).

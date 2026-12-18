# Executed Validation & Verification Results

- **Date executed:** `2026-12-18`
- **Command:** `python evaluation/run_evaluation.py` and `python -m unittest discover -s tests -v`
- **Automated unit & parity test status:** 100% PASS (including 150/150 utterance parity and 24/24 batch math parity between Python `src/bozor_hisob/` and browser JavaScript `docs/parser.js`, plus 9/9 browser self-tests in `docs/tests.html`).

## 1. H1 — Uzbek Utterance Parsing Benchmark (`n = 150`)

| Corpus Tier | Domain Uzbek Parser (Exact Match, 95% Wilson CI) | Keyword/Regex Baseline (Exact Match, 95% Wilson CI) | Gain (pp) | Paired McNemar p-value |
| :--- | :---: | :---: | :---: | :---: |
| `clean_latin` (`n = 50`) | **50/50 (100.0%, [92.87, 100.00])** | 45/50 (90.0%, [78.64, 95.65]) | +10.0 pp | 0.0625 |
| `cyrillic_and_colloquial` (`n = 50`) | **48/50 (96.0%, [86.54, 98.90])** | 4/50 (8.0%, [3.15, 18.84]) | +88.0 pp | 1.137e-13 |
| `simulated_asr_noise` (`n = 50`) | **42/50 (84.0%, [71.49, 91.66])** | 4/50 (8.0%, [3.15, 18.84]) | +76.0 pp | 7.276e-12 |
| **Overall (`n = 150`)** | **140/150 (93.33%, [88.16, 96.34])** | **53/150 (35.33%, [28.14, 43.26])** | **+58.0 pp** | **1.292e-26** |

- **Paired 2x2 table (Overall):** both correct = `53`, domain only = `87`, baseline only = `0`, both wrong = `10`.
- **Parsing latency (`15,000` timed parses):** domain parser `p50 = 0.0247 ms`, `p95 = 0.0484 ms` (well below the 50 ms budget, zero external API calls).
- **Error analysis (`10 / 150` unresolved hard cases, saved in `results/parser_error_analysis.csv`):**
  - Missing currency word (`ming`/`so'm`) in hurried or noisy speech (`3` cases: `U079`, `U124`, `U130`),
  - Generic or heavily truncated product token (`4` cases: `U078`, `U123`, `U128`, `U129`),
  - Dropped weight unit (`2` cases: `U125`, `U127`),
  - Misheard action verb (`1` case: `U126`).
  - Rather than silently writing a guessed transaction into financial records, the app flags missing fields on the one-tap confirmation card so the vendor can correct them before saving.

## 2. H1 — Discrete Interaction Effort Comparison

| Transaction Type | Voice + 1-Tap Confirm | Voice Expected (93.3% Exact Match) | Voice Expected (84.0% Noisy Tier) | Manual Entry Form | Reduction (Expected Overall) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Sale | 2 steps | 2.13 steps | 2.32 steps | 6 steps | **-64.5%** |
| Spoilage | 2 steps | 2.13 steps | 2.32 steps | 5 steps | **-57.4%** |

## 3. H2 — Spoilage-Adjusted Break-Even Evaluation (`n = 24` Scenarios)

- **Underpricing risk detection:** Spoilage-adjusted model flagged underpricing risks in **16/24 scenarios (66.7%, 95% Wilson CI [46.71%, 82.03%])** vs. **0/24 (0.0%)** for naive gross-revenue tracking.
- **Market ceiling breach detection:** Adjusted model detected break-even prices exceeding the market ceiling in **8/24 scenarios** vs. **0/24** for naive tracking.
- **Hidden break-even pricing error prevented (`adjusted - naive` across spoiled deficit scenarios):** `min = 1,402.78 UZS/kg`, `median = 10,821.43 UZS/kg`, `max = 42,358.98 UZS/kg`.
- **Exact theoretical morning spoilage switch-points (`s* = (1 - P_buy / P_ceiling) * 100%`):**
  - Grapes (`20,000 / 30,000 UZS`): `s* = 33.33%`
  - Raisins (`42,000 / 60,000 UZS`): `s* = 30.00%`
  - Apples (`12,000 / 18,000 UZS`): `s* = 33.33%`
  - Pomegranates (`18,000 / 27,000 UZS`): `s* = 33.33%`
  - Cherries (`28,000 / 42,000 UZS`): `s* = 33.33%`

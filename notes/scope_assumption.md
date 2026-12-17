# Scope Boundary & Key Assumptions

## In-Scope
1. Daily batch tracking for 3 to 5 perishable produce products (`uzum` / grapes, `mayiz` / raisins, `olma` / apples, `anor` / pomegranates, `gilos` / cherries) measured in grams/kilograms and Uzbek som (UZS).
2. Browser-based Uzbek speech input (`Web Speech API uz-UZ`), deterministic Uzbek utterance parsing (Latin/Cyrillic normalization, spoken numerals, weight and currency units, fuzzy product matching), one-tap confirmation, and manual entry fallback.
3. Spoilage-adjusted real-time break-even calculations: remaining stock (kg), cumulative revenue vs. batch purchase cost (UZS), net profit or remaining deficit (UZS), spoilage loss (UZS), and dynamic minimum break-even price per remaining kilogram.
4. Client-side persistence (`LocalStorage`), audit log (raw spoken phrase next to confirmed entry), CSV/JSON daily report export, and bilingual (`UZ`/`EN`) interface.
5. Controlled evaluation in Python comparing the domain-specific Uzbek parser against a simple keyword/regex baseline on 150 curated utterances, screen-tap interaction count comparison (voice vs. manual form), and 24 simulated trading-day scenarios.

## Out-of-Scope
1. Native iOS/Android applications, Telegram bot integrations, user accounts/authentication, or paid cloud databases.
2. External cloud LLM APIs (ChatGPT, Gemini, Claude) or custom neural ASR model training/fine-tuning.
3. Tax reporting, fiscal cash registers (OFD), payroll, stall rent/overhead allocation, multi-currency conversion, or double-entry accounting.
4. Large supermarket SKU catalogs, barcode scanning, or multi-warehouse inventory transfers.
5. Live field trials or user-satisfaction questionnaires with real bazaar vendors (explicitly documented as Future Work).

## Explicit Domain Assumptions
- **Negotiated pricing:** Buyers negotiate total transaction prices rather than fixed sticker prices; the parser captures total UZS paid for the stated quantity (e.g., `1.5 kilo uzum 45 mingga sotdim` -> 1.5 kg, 45,000 UZS total).
- **Unit convention:** All weights normalize internally to kilograms (`kg`), where 1,000 g = 1.0 kg; all monetary amounts normalize to integer Uzbek som (`UZS`), where `1 ming` = 1,000 UZS.
- **Data provenance:** Both `data/uzbek_utterances.csv` and `data/trading_day_scenarios.json` are author-constructed synthetic evaluation datasets calibrated to realistic Uzbek market produce prices and speech patterns, transparently labelled as `author_constructed_synthetic`.

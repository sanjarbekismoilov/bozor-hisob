# Engineering & Design Decisions Log

| Date | Decision | Rationale |
| :--- | :--- | :--- |
| 2026-12-17 | Use static mobile web app (HTML/CSS/JS on GitHub Pages) instead of a Telegram bot or native app | Avoids phone-number registration barriers, third-party bot tokens, paid hosting, and server sleep; works directly in mobile Chrome over HTTPS (required for microphone access). |
| 2026-12-17 | Use browser Web Speech API (`uz-UZ`) with editable 1-tap preview and manual fallback | Zero API cost and zero backend setup; editable confirmation protects daily financial records from noisy-market transcription errors and supports non-Chrome browsers via manual entry. |
| 2026-12-17 | Use a deterministic rule-based Uzbek parser instead of a cloud LLM API | For 3 to 5 daily products and short market phrases, deterministic parsing executes locally in milliseconds, costs zero money, produces fully explainable rules, and avoids numeric hallucinations or API quota failures. |
| 2026-12-17 | Keep core Python engine dependency-free (Python standard library) | Ensures easy reproduction on any machine and allows exact 1-to-1 logic parity with the browser JavaScript implementation (using identical Levenshtein distance and normalization rules). |
| 2026-12-17 | Construct an explicit, openly documented 150-utterance Uzbek test corpus and 24 simulated trading days | Avoids unguaranteed field-study dependencies while enabling transparent, reproducible evaluation of clean, Cyrillic/colloquial, and simulated speech-recognition error cases. |
| 2026-12-17 | Include `UZ` / `EN` bilingual UI toggle in the upcoming mobile web app | Lets Uzbek vendors read Uzbek labels while enabling English-speaking thesis evaluators to inspect all dashboard metrics and audit logs directly. |
| 2026-12-18 | Add `docs/.nojekyll` and GitHub Actions CI workflow (`.github/workflows/ci.yml`) | Prevents Jekyll overhead on GitHub Pages static PWA deployment and automatically verifies Python + Node.js parity tests on every push to `main`. |
| 2026-12-18 | Replace bare `s*` symbol on product cards with plain UZ/EN label (`maks. chirish chegarasi` / `max spoilage limit`) and link `tests.html` in footer | Makes break-even risk thresholds immediately clear to non-technical vendors and allows one-click verification of browser self-tests on the live page. |

# AI log

Three records in one file: how you used AI, what the critic found, and your examiner practice. Add
rows as you go; the rubric (criterion 5) looks for this file.

## 1. AI use
One row per meaningful use, as the syllabus requires. It also shows which parts you need to be able
to explain at the demo.

| Date | Who | Tool and model | What we asked | What we kept or changed | How we checked it |
|---|---|---|---|---|---|
| 2026-12-03 | Lara Shannon | Claude (Opus 5.5), Claude app | Draft pricing.py, tests/test_hedging.py and app.py from our presentation and the course template | Kept as drafted; the AI marked the two Hull numbers "TO VERIFY" because it could not see our textbook | 24 tests passed; Sandra checked both Hull examples in our textbook (2026-12-05); ran the app on the laptop and on Streamlit |
| 2026-12-06 | Lara Shannon | Claude (Opus 5.5), Claude app | Why EIA showed no recent futures data; which EIA series to use | Used EIA's Jan 2019–Mar 2024 window, since EIA stopped publishing futures after April 2024 | Laura downloaded the data from EIA herself; series codes checked on the EIA page |
| 2026-12-06 | Lara Shannon | Claude (Opus 5.5), Claude app | Draft fixes for the critic's findings | Kept check_monthly_prices, tests/test_data.py, the chart-range fix and tests/test_risk_chart.py | pytest: 42 passed; re-ran the critic, which found no calculation errors |
| 2026-12-06 | Lara Shannon | GitHub Copilot, critic agent | Two adversarial reviews of the code, tests and data | Findings and fixes in section 2 | Approved each command one at a time after reading it; no "Allow All" |

## 2. Critic review
Run the critic agent in a **new chat session**, before each milestone and before the demo. Log every
finding, including the ones you decide not to fix, and say why. Check each finding yourself: a
second agent's opinion is not proof.

| Date | Commit reviewed | Finding | Severity (high/med/low) | What we did | Test added |
| 2026-12-06 | fa0f901 | README data table blank: no source, date or terms of use | medium | Filled in EIA series, units, date range, access date and terms (a34a93c) | — |
| 2026-12-06 | fa0f901 | App silently dropped missing rows and kept duplicate dates, which could merge months across gaps | medium | Added check_monthly_prices; the app now rejects missing, duplicate, unsorted or non-monthly rows (a34a93c) | tests/test_data.py: 7 validation tests |
| 2026-12-06 | fa0f901 | Test file still said the Hull numbers were AI-supplied | low | Sandra had verified them on 2026-12-05; updated the note (a34a93c) | — |
| 2026-12-06 | fa0f901 | No tests on the data snapshot | medium | Added snapshot tests: file name, columns, clean monthly data, $/gal range, h* = regression slope on real data (a34a93c) | tests/test_data.py: 5 snapshot tests |
| 2026-12-06 | a34a93c | Risk chart stopped at h = 1.5, so the minimum could fall off the chart when h* > 1.5 | medium | Chart range now always includes h*; new functions hedged_std_at and hedge_ratio_grid | tests/test_risk_chart.py: 6 tests |
| 2026-12-06 | a34a93c | Data source had no EIA series codes or links | low | Added both series codes (EER_EPJK_PF4_RGC_DPG, EER_EPD2F_PE1_Y35NY_DPG) and EIA page links to the README | — |

## 3. Examiner practice
Before the demo, run the examiner agent with `RUBRIC.md` and paste its report here. Practice scores
do not determine grades.

- Date and commit reviewed: 2026-12-06, commit fed5556
- Team members (3-5), GitHub usernames, and own-commit links: Lara Shannon (larashannon), Laura Dressendofer (LauraDressendofer), Sandra Vijayan (5sandracodes-ai)
- Evidence inspected and evidence it could not see: Code, tests, data and RUBRIC.md; it did not see the live app, the AI log or commit links

| Criterion | Level | Maximum | Awarded | Evidence and next step |
|---|---|---|---|---|
| 1. Finance | 2 | 25 | 16.25 | Purpose clear; basis and hedge calculations need clearer explanation |
| 2. Verification | 2 | 25 | 16.25 | Recognized a test but could not justify it; practice explaining each check |
| 3. Working app | 3 | 10 | 8.50 | Structure and data tests supported; no live demo this round |
| 4. Data and privacy | 3 | 10 | 8.50 | Units and date range clear; chart range is a scenario, not the data |
| 5. Agent supervision | — | 10 | — | Not assessed; point to AI_LOG sections 1–2 next time |
| 6. Group presentation and demo (practice) | 2 | 15 | 9.75 | Needed prompting; practice with the full team on Monday |

| Student | GitHub username | Own-account commit link | Criterion 7 (5 or 0) |
|---|---|---|---|
| | | | |
2026-12-06 | GitHub Copilot, examiner agent | Six-question practice quiz (Lara only) | Recorded answers and corrections; no files changed | Reviewed against the repository and RUBRIC.md; live app and commit links not shown. Next: full-team practice on Monday.

Use the level conversion in `RUBRIC.md`. Mark evidence the examiner could not see "not assessed",
and report a complete total only when every criterion is assessed.

### Six-question demo practice — 2026-12-06

GitHub Copilot, Copilot SDK in VS Code, quizzed Lara Shannon on the financial question, futures formula, basis changes, full-hedge verification, and data-versus-scenario labeling.

Lara identified the airline hedging purpose and that users choose scenarios. Corrections covered: the app compares possible future prices rather than predicting one; the futures formula is not a strike price; hedge ratios are decimals; basis is jet fuel minus heating oil; and the chart range is a scenario range, not the EIA data range.

Key corrections:
- 80% hedge at S_T = $4.00 and F0 = $2.50: $2.80/gal.
- Basis +$0.35/gal with a full hedge: F0 + basis = $2.85/gal.
- The independent full-hedge test is test_full_hedge_leaves_only_basis_risk.
- EIA data covers January 2019–March 2024 and is used for the minimum-variance estimate.

Practice rubric: Criterion 1 level 2; Criterion 2 level 2; Criterion 3 level 3; Criterion 4 level 3; Criterion 5 not assessed; Criterion 6 level 2. Live app evidence and own-account commit links were unavailable. No files changed during the quiz.
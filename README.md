# Airline Fuel Hedging App

MSF 8615 Derivatives, Villanova University · Team: Lara Shannon, Laura Dressendofer, Sandra Vijayan

**Live app:** https://app-project-meqfsfdqytk8w9zbqnqwjk.streamlit.app

## The question
An airline must buy jet fuel at a future date. If it hedges with heating-oil futures, call options
or a collar, what will it actually pay per gallon, what does the hedge cost, and how much risk is
left? Because jet fuel is hedged with heating oil, part of the risk (the basis) cannot be hedged.

## Inputs and outputs
- **Inputs:** gallons to buy; months until the purchase; heating-oil futures price today and the basis (jet minus heating oil), in dollars per gallon; futures volatility and risk-free rate (% per year); hedge ratio; option strikes (dollars per gallon); a basis-change scenario (dollars per gallon); and, for the hedge ratio, σ_S, σ_F and ρ from Hull's example, a dated data file or the user.
- **Outputs:**
  - *Effective fuel cost* chart: what the airline pays per gallon at each possible jet fuel price,
    unhedged and under the three hedges (the chart from slide 2 of our presentation).
  - Total fuel bill in \$ millions at five prices; number of futures contracts; option premiums.
  - *How much to hedge*: the minimum-variance hedge ratio h*, contracts needed, share of variance
    removed (ρ²) and the risk left, with a chart of risk against the hedge ratio.

## Data
The price data come from the U.S. Energy Information Administration (EIA): monthly U.S. Gulf Coast kerosene-type jet fuel spot prices and monthly New York Harbor No. 2 heating oil futures (contract 1), both in dollars per gallon, from January 2019 to March 2024. EIA stopped publishing futures prices after April 2024, so the data ends in March 2024 and does not include the 2026 fuel shock. Both series are on the same monthly dates, so the app can compare them directly.

| File in `data/` | Source | Date and time saved | Terms of use: can it be public? |
|---|---|---|---|
| eia_jet-heatingoil_2026-12-06.csv | EIA: U.S. Gulf Coast Kerosene-Type Jet Fuel Spot Price FOB (monthly) and NY Harbor No. 2 Heating Oil Futures Contract 1 (monthly), $/gal, Jan 2019–Mar 2024 | 2026-12-06, about 6:36 PM ET | Yes. EIA data is public domain. Credit: "Source: U.S. Energy Information Administration (Dec 2026)." |

- Jet fuel: EIA series `EER_EPJK_PF4_RGC_DPG` (monthly), from https://www.eia.gov/dnav/pet/PET_PRI_SPT_S1_M.htm
- Heating-oil futures: EIA series `EER_EPD2F_PE1_Y35NY_DPG` (monthly), from https://www.eia.gov/dnav/pet/PET_PRI_FUT_S1_M.htm. That page states that futures prices after April 5, 2024, are not available, which is why our data ends in March 2024.

Without a data file, the app uses Hull's textbook example for σ_S, σ_F and ρ, and hypothetical
market inputs (futures price \$2.50/gal as on slide 2, basis 0, volatility 35%, rate 4%). The app
labels these as scenarios on screen.

## Method
Per gallon, on the purchase date, with jet fuel price S_T, futures price F_T = S_T − b_T
(b = basis, jet minus heating oil, Hull's "spot minus futures") and hedge ratio h:

| Strategy | What the airline pays per gallon |
|---|---|
| Unhedged | S_T |
| Futures: long h gallons of futures per gallon at F₀ | S_T − h(F_T − F₀). With h = 1 this is F₀ + b_T: only basis risk is left (Hull, Ch. 3) |
| Call cap at K | S_T − h·max(F_T − K, 0) + h·c·e^{rT} |
| Collar: long call at K₂, short put at K₁ | S_T − h[max(F_T − K₂, 0) − max(K₁ − F_T, 0)] + h(c − p)e^{rT} |

- **Option premiums** c and p: Black's model for European options on futures (Hull, Ch. 18). They
  are paid today, so we carry them to the purchase date at the risk-free rate (e^{rT}).
- **Hedge ratio:** minimum-variance h* = ρ·σ_S/σ_F; contracts N* = h*·Q_A/Q_F, with Q_F = 42,000
  gallons per NYMEX heating-oil contract (Hull, Ch. 3). Hedge effectiveness = ρ²; risk left
  = σ_S·√(1 − ρ²).
- **Assumptions:** European options that expire on the purchase date; the futures position is closed
  on the purchase date; no daily settlement or interest on margin; constant volatility and rates;
  the basis change is a scenario the user chooses, not a forecast.

## Tests
Run `pytest`. Each test compares the code with a number checked independently:
- `tests/test_pricing.py`: Black-Scholes prices match Hull's Chapter 15 example; put-call parity holds.
- `tests/test_hedging.py` (20 tests):
  - Hedge ratio and contracts match Hull's Ch. 3 airline example (h* ≈ 0.78, 37 contracts).
  - h* equals the slope of a regression of ΔS on ΔF (a second method); the estimator recovers
    inputs from hand-built data where the answer is known (h* = 0.5).
  - Black's put matches Hull's Ch. 18 crude-oil futures example (p ≈ 1.12); Black's call equals the
    Black-Scholes call on F₀e^{−rT}; put-call parity for futures options holds.
  - Slide 2 hand calculation: 80% swapped at \$2.50 pays \$2.80 at \$4.00 and \$2.40 at \$2.00.
  - A full hedge always pays F₀ + b_T; h = 0 equals unhedged; the call caps the cost at
    K + premium; a collar with both strikes at F₀ equals the futures hedge (no arbitrage).
  - Invalid inputs (ρ above 1, negative gallons, floor above cap, missing data) are rejected.
 - `tests/test_data.py` (12 tests): the data check rejects missing values, duplicate dates, missing months, unsorted dates and non-positive prices; the EIA file has a dated name, the right columns, clean monthly rows and prices in dollars per gallon; and on the real data, h* equals the regression slope (1.05).
- `tests/test_risk_chart.py` (6 tests): the risk chart's lowest point is h* even when h* is above 1.5 or negative; the curve equals σ_S at h = 0 and σ_S·√(1 − ρ²) at h*.
- In total `pytest` runs 42 tests, all passing.
- Tolerances: ±0.005 for textbook values, which Hull rounds to two decimals; 1e-12 for identities.
- What the tests cannot show: whether the model's assumptions fit a real airline, or whether
  future volatility and correlation will match the past.

The agent skill in `.agents/skills/check-the-numbers/` tells coding agents how to add checks like these.

## How to run
In a GitHub Codespace, or in VS Code on your laptop (first follow
[`docs/local-setup.md`](docs/local-setup.md); this also works where Codespaces are blocked):
```
pip install -r requirements.txt
pytest
streamlit run app.py
```
New to Streamlit? [`docs/streamlit.md`](docs/streamlit.md) explains how an app works (the script
reruns from top to bottom on every click), with caching, layout and deployment.

## Limitations
**What the app can't tell you**

- **Whether to hedge, or which hedge is "best."** The app shows the effective fuel cost, the premium and the leftover risk for each strategy. Choosing among them depends on the airline's risk appetite, budget and competitors' hedging, none of which the app models.
- **The future jet fuel price.** The x-axis is a range of possible prices on the purchase date, not a forecast. The app gives no probabilities for those prices.
- **Basis risk you haven't entered.** Jet fuel is hedged with heating-oil (NY Harbor ULSD) futures, so the hedge is only as good as the jet–heating oil relationship. The app only shows the basis change you type in on the slider. A real basis move can be larger, and the hedge ratio estimated from past data may not hold in the future.
- **Real-world costs and frictions.** It ignores margin calls and the cash flow from daily settlement, bid–ask spreads, brokerage fees, taxes and hedge-accounting rules. Contracts can only be traded in whole numbers (for example 38.1 is shown, but you would trade 38).
- **Exact option prices.** Calls and collars are priced with Black's model (Hull Ch. 17/18), which assumes constant volatility and lognormal futures prices and treats the options as European. Real heating-oil options are usually American and show a volatility smile, so market premiums will differ.
- **Rolling and timing.** It assumes one futures contract runs to the purchase date. It does not model rolling contracts forward, delivery months that don't match the purchase date, or the airline's fuel use spread over several dates.

**Which inputs are made-up scenarios**

Every market input in the sidebar is a hypothetical scenario (it matches slide 2 of our presentation), not an observed price:

- Heating-oil futures price F₀ ($/gal)
- Basis today (jet spot − futures, $/gal) and the change in basis by the purchase date
- Futures volatility σ (% per year)
- Risk-free rate r (% per year)
- Call/collar cap strike and collar floor strike ($/gal)

The exposure (gallons, months until purchase) and the hedge ratio are choices the user makes. Only the "How much to hedge" tab uses real historical data, and only once `data/eia_jet-heatingoil_*.csv` is in the repo.

## AI use
Claude (Anthropic, Opus 5.5) drafted `pricing.py`, `app.py` and the tests from our presentation and the course template, and later drafted fixes for the critic's findings. We reviewed and ran all of it, checked the Hull numbers in our own textbook, downloaded and checked the EIA data ourselves, and ran the critic (GitHub Copilot) twice; it found no calculation errors and six issues, all fixed and tested. Details in `AI_LOG.md`.

## Team contributions
| Name | GitHub username | Main contributions |
|---|---|---|
| Lara Shannon | larashannon | Set up the repository; formulas, tests and app page (with AI, reviewed); deployment; ran the critic and fixed its findings |
| Laura Dressendofer | LauraDressendofer | EIA price data (dated file, series and terms of use); README Data section |
| Sandra Vijayan | 5sandracodes-ai | Checked the Hull examples in our textbook; README Limitations section |

---

## Project objective: explain and verify
The team can explain what the app computes, why the method fits the question, and how each
displayed number was verified, and every member presents part of the group demo. The team is
responsible for the output, whoever or whatever wrote the code. The evidence: tests against
independent numbers (`tests/`) and `AI_LOG.md` (AI use, the critic's review, examiner practice),
scored against [`RUBRIC.md`](RUBRIC.md). Every member also makes at least one commit under their
own GitHub account (criterion 7).

## Files in this repository
| File | Who uses it | What it is for |
|---|---|---|
| `README.md` | You | This page: the question, data, method, checks, limitations and team |
| `AI_LOG.md` | You | How you used AI, the critic's findings and your fixes, and examiner practice |
| `RUBRIC.md` | You read it | How the app is graded |
| `AGENTS.md` | The agent | Standing rules it reads every session. Add a rule when it repeats a mistake |
| `PLAN.md` | The agent | Notes on the current task, so a new session can pick up where the last one stopped |
| `app.py`, `pricing.py`, `tests/`, `data/` | Code | The page, the formulas, the checks, the dated data files |
| `docs/` | You, when needed | Guides: [laptop setup](docs/local-setup.md), [coding agents](docs/agent-setup.md), [Streamlit](docs/streamlit.md), [git as a team](docs/git-and-teamwork.md) |

To read a `.md` file with its formatting: on github.com, click it. In a Codespace, right-click it
and choose **Open Preview** (Ctrl+Shift+V).

## Working with agents
Set up the agent you want with [`docs/agent-setup.md`](docs/agent-setup.md): GitHub Copilot (free
for students), Antigravity CLI, Codex or Claude Code. All of them read `AGENTS.md`. Use each tool's
built-in plan mode to plan a step. Two review helpers live in `.github/agents/`:
- `critic`: adversarial review in a new session; cannot edit files; findings go in `AI_LOG.md`
- `examiner`: asks practice questions for the group demo and scores them against `RUBRIC.md`

In Copilot, pick them from the agent menu. In other tools, start a new session and ask the agent
to read the file and follow it (`docs/agent-setup.md` has the prompt).

## Working as a team
See [`docs/git-and-teamwork.md`](docs/git-and-teamwork.md): pull before you start, one owner per
file, push when a piece of work is done, and what to do when git reports a merge conflict.

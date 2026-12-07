"""Airline fuel hedging: what does a hedge do to the fuel bill?

Run with:  streamlit run app.py
Formulas live in pricing.py (tested in tests/). This file only reads inputs and shows results.
"""
from math import exp
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from pricing import (
    GALLONS_PER_CONTRACT,
    black76_call,
    black76_put,
    check_monthly_prices,
    cost_call_cap,
    cost_collar,
    cost_futures,
    cost_unhedged,
    estimate_hedge_inputs,
    hedge_effectiveness,
    hedge_ratio_grid,
    hedged_std,
    hedged_std_at,
    min_variance_hedge_ratio,
    optimal_contracts,
)

st.set_page_config(page_title="Airline fuel hedging", page_icon="✈️", layout="wide")
st.title("Airline fuel hedging")
st.markdown(
    "An airline must buy jet fuel at a future date. Jet fuel has no liquid futures market, so it "
    "hedges with **heating-oil futures** or **options on them**. How does each hedge change what "
    "it pays per gallon, what does the hedge cost, and how much risk is left?"
)

DATA_DIR = Path(__file__).parent / "data"


@st.cache_data
def load_price_file(path: str) -> pd.DataFrame:
    """Read a dated CSV with columns date, jet_spot, ho_futures ($/gal). Rows are not dropped or
    reordered: check_monthly_prices rejects a file with gaps, duplicates or missing values."""
    return pd.read_csv(path, parse_dates=["date"])


# ---------------------------------------------------------------------------
# Sidebar inputs
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Exposure")
    gallons = st.number_input("Jet fuel to buy (gallons)", min_value=42_000, value=2_000_000, step=100_000)
    T_months = st.slider("Months until the purchase", 1, 24, 6)
    T = T_months / 12

    st.header("Market today")
    st.caption("Hypothetical scenario, matching slide 2 of our presentation. Replace with dated data.")
    F0 = st.number_input("Heating-oil futures price F₀ (\\$/gal)", min_value=0.10, value=2.50, step=0.05)
    basis0 = st.number_input("Basis today: jet spot − futures (\\$/gal)", value=0.00, step=0.05)
    sigma = st.slider("Futures volatility σ (% per year)", 5, 100, 35) / 100
    r = st.slider("Risk-free rate r (% per year)", 0.0, 10.0, 4.0, 0.25) / 100

    st.header("Hedge")
    h = st.slider("Hedge ratio h (share of gallons hedged)", 0.0, 1.5, 0.80, 0.05)
    K_cap = st.number_input("Call / collar cap strike (\\$/gal)", min_value=0.10, value=2.75, step=0.05)
    K_floor = st.number_input("Collar floor strike (\\$/gal)", min_value=0.10, value=2.25, step=0.05)

    st.header("Basis risk scenario")
    basis_change = st.slider(
        "Change in basis by purchase date (\\$/gal)", -0.50, 1.00, 0.00, 0.05,
        help="Positive = jet fuel rises more than heating oil (a wider crack spread, as in 2022 and 2026).",
    )

if K_floor > K_cap:
    st.error("The collar floor strike must be at or below the cap strike. Fix it in the sidebar.")
    st.stop()

basis_T = basis0 + basis_change
S0 = F0 + basis0  # implied jet spot price today

call_prem = black76_call(F0, K_cap, r, sigma, T)
put_prem = black76_put(F0, K_floor, r, sigma, T)
collar_prem = call_prem - put_prem
n_contracts = optimal_contracts(h, gallons)

tab_cost, tab_ratio, tab_method = st.tabs(["Effective fuel cost", "How much to hedge", "Method and checks"])

# ---------------------------------------------------------------------------
# Tab 1: effective cost
# ---------------------------------------------------------------------------
with tab_cost:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Futures contracts (42,000 gal)", f"{n_contracts:,.1f}", help="N = h × gallons / 42,000; round to trade")
    c2.metric("Call premium", f"${call_prem:.3f}/gal")
    c2.caption(f"Total: \\${call_prem * h * gallons:,.0f} for {h * gallons:,.0f} gal hedged")
    c3.metric("Collar net premium", f"${collar_prem:.3f}/gal")
    c3.caption(f"Total: \\${collar_prem * h * gallons:,.0f} (call − put)")
    c4.metric("Jet fuel today", f"${S0:.2f}/gal")

    lo, hi = max(0.05, 0.4 * S0), 2.0 * S0
    S_T = np.linspace(lo, hi, 121)
    curves = {
        "Unhedged": cost_unhedged(S_T),
        f"Futures, {h:.0%} hedged at ${F0:.2f}": cost_futures(S_T, F0, h, basis_T),
        f"Call cap at ${K_cap:.2f}": cost_call_cap(S_T, F0, K_cap, r, sigma, T, h, basis_T),
        f"Collar ${K_floor:.2f}–${K_cap:.2f}": cost_collar(S_T, F0, K_floor, K_cap, r, sigma, T, h, basis_T),
    }
    df = pd.DataFrame(curves, index=S_T).reset_index(names="Jet fuel price at purchase ($/gal)")
    long = df.melt(id_vars=df.columns[0], var_name="Strategy", value_name="Effective cost ($/gal)")
    chart = (
        alt.Chart(long)
        .mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X(df.columns[0], scale=alt.Scale(zero=False)),
            y=alt.Y("Effective cost ($/gal)", scale=alt.Scale(zero=False)),
            color=alt.Color("Strategy", legend=alt.Legend(orient="bottom", columns=2)),
            tooltip=[alt.Tooltip(df.columns[0], format=".2f"), "Strategy", alt.Tooltip("Effective cost ($/gal)", format=".3f")],
        )
        .properties(height=420, title="Effective fuel cost vs. market jet fuel price at purchase")
    )
    st.altair_chart(chart, width="stretch")

    st.markdown(
        f"**How to read it.** The x-axis is the jet fuel price on the purchase date; the y-axis is what the "
        f"airline really pays per gallon after the hedge's gain or loss. The steeper the line, the more of the "
        f"price risk the airline still carries. The futures hedge lowers the slope to {1 - h:.0%} of the market "
        f"move but gives up the savings when prices fall. The call caps the cost for a premium paid up front. "
        f"The collar caps the cost and pays for part of the cap by giving up savings below the floor."
    )
    if basis_change != 0:
        st.warning(
            f"Basis scenario: jet fuel moves \\${basis_change:+.2f}/gal relative to heating oil. Every hedged line "
            f"shifts, because the hedge pays on heating oil, not jet fuel. This is the basis risk from our "
            f"presentation (the 2022 and 2026 crack-spread shocks)."
        )

    st.subheader("Total fuel bill at selected prices")
    picks = np.round(np.array([0.6, 0.8, 1.0, 1.2, 1.6]) * S0, 2)
    rows = {"Jet fuel price at purchase": [f"${p:.2f}" for p in picks]}
    for name, fn in [
        ("Unhedged", lambda s: cost_unhedged(s)),
        ("Futures", lambda s: cost_futures(s, F0, h, basis_T)),
        ("Call cap", lambda s: cost_call_cap(s, F0, K_cap, r, sigma, T, h, basis_T)),
        ("Collar", lambda s: cost_collar(s, F0, K_floor, K_cap, r, sigma, T, h, basis_T)),
    ]:
        rows[name] = [f"${fn(p) * gallons / 1e6:,.2f}M" for p in picks]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption(
        "Option premiums are carried to the purchase date at the risk-free rate. Market inputs in the "
        "sidebar are hypothetical scenarios, not observed prices, unless a dated data file is loaded."
    )

# ---------------------------------------------------------------------------
# Tab 2: minimum-variance hedge ratio
# ---------------------------------------------------------------------------
with tab_ratio:
    st.markdown(
        "Because the hedge is on heating oil, hedging 100% of the gallons is not the lowest-risk choice. "
        "The **minimum-variance hedge ratio** h* = ρ·σ_S/σ_F picks the size that leaves the least risk "
        "(Hull, Ch. 3)."
    )
    files = sorted(DATA_DIR.glob("*.csv"))
    options = ["Hull's airline example (textbook)"] + [f"Data file: {f.name}" for f in files] + ["Enter my own"]
    source = st.radio("Where do σ_S, σ_F and ρ come from?", options)

    if source.startswith("Hull"):
        sigma_s, sigma_f, rho = 0.0263, 0.0313, 0.928
        st.caption("Hull, Ch. 3 cross-hedging example: monthly std. dev. of price changes, \\$/gal. Textbook inputs, not today's market.")
    elif source.startswith("Data file"):
        path = DATA_DIR / source.split(": ", 1)[1]
        try:
            prices = load_price_file(str(path))
            check_monthly_prices(prices["date"], prices["jet_spot"], prices["ho_futures"])
            est = estimate_hedge_inputs(prices["jet_spot"].to_numpy(), prices["ho_futures"].to_numpy())
        except (ValueError, KeyError) as e:
            st.error(f"Could not use {path.name}: {e}. It needs columns date, jet_spot, ho_futures in \\$/gal.")
            st.stop()
        sigma_s, sigma_f, rho = est["sigma_s"], est["sigma_f"], est["rho"]
        st.caption(
            f"Estimated from {est['n_changes']} price changes, {prices['date'].min():%b %d, %Y} to "
            f"{prices['date'].max():%b %d, %Y}. The horizon is the file's frequency (one row to the next)."
        )
        st.line_chart(prices.set_index("date")[["jet_spot", "ho_futures"]], y_label="$/gal")
    else:
        sigma_s = st.number_input("σ_S: std. dev. of jet fuel price changes (\\$/gal)", min_value=0.0001, value=0.03, format="%.4f")
        sigma_f = st.number_input("σ_F: std. dev. of futures price changes (\\$/gal)", min_value=0.0001, value=0.03, format="%.4f")
        rho = st.slider("ρ: correlation of the changes", -1.0, 1.0, 0.90, 0.01)

    h_star = min_variance_hedge_ratio(sigma_s, sigma_f, rho)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Optimal hedge ratio h*", f"{h_star:.3f}")
    m2.metric("Contracts for your gallons", f"{round(optimal_contracts(max(h_star, 0), gallons)):,}",
              help=f"h* × {gallons:,.0f} / {GALLONS_PER_CONTRACT:,}, rounded")
    m3.metric("Variance removed (ρ²)", f"{hedge_effectiveness(rho):.1%}")
    m4.metric("Risk left per gallon (std dev)", f"${hedged_std(sigma_s, rho):.4f}")
    m4.caption(f"Unhedged: \\${sigma_s:.4f} per gallon")

    hs = hedge_ratio_grid(h_star)
    sd = hedged_std_at(hs, sigma_s, sigma_f, rho)
    risk_df = pd.DataFrame({"Hedge ratio h": hs, "Std dev of hedged cost ($/gal)": sd})
    line = alt.Chart(risk_df).mark_line(strokeWidth=2.5).encode(x="Hedge ratio h", y="Std dev of hedged cost ($/gal)")
    rule = alt.Chart(pd.DataFrame({"h": [h_star]})).mark_rule(strokeDash=[4, 4]).encode(x="h")
    st.altair_chart((line + rule).properties(height=320, title="Risk left after hedging, by hedge ratio"), width="stretch")
    st.markdown(
        f"Risk is lowest at h* = {h_star:.2f} (dashed line). Hedging more than that adds heating-oil risk "
        f"the airline doesn't have. The sidebar hedge ratio is set to {h:.2f}; use h* there for the "
        f"lowest-risk hedge."
    )

# ---------------------------------------------------------------------------
# Tab 3: method
# ---------------------------------------------------------------------------
with tab_method:
    st.markdown(
        r"""
**Effective cost per gallon** on the purchase date, with jet price $S_T$, futures price
$F_T = S_T - b_T$ (b = basis, jet minus heating oil) and hedge ratio $h$:

| Strategy | Cost per gallon |
|---|---|
| Unhedged | $S_T$ |
| Futures (long $h$ at $F_0$) | $S_T - h\,(F_T - F_0)$; with $h=1$ this is $F_0 + b_T$ (Hull, Ch. 3) |
| Call cap at $K$ | $S_T - h\max(F_T-K,0) + h\,c\,e^{rT}$ |
| Collar (long call $K_2$, short put $K_1$) | $S_T - h[\max(F_T-K_2,0) - \max(K_1-F_T,0)] + h\,(c-p)\,e^{rT}$ |

**Option premiums:** Black's model for European options on futures (Hull, Ch. 18):
$c = e^{-rT}[F_0N(d_1) - KN(d_2)]$, $p = e^{-rT}[KN(-d_2) - F_0N(-d_1)]$,
$d_1 = \frac{\ln(F_0/K) + \sigma^2T/2}{\sigma\sqrt{T}}$, $d_2 = d_1 - \sigma\sqrt T$.

**Hedge ratio:** $h^* = \rho\,\sigma_S/\sigma_F$; contracts $N^* = h^* Q_A / Q_F$ with $Q_F$ = 42,000 gallons (Hull, Ch. 3).

**Assumptions:** European options expiring on the purchase date; futures closed on the purchase date;
no marking-to-market or margin interest; constant volatility and rates; the basis change is a scenario you set.

**Checks** (run `pytest`): Hull's airline example (h* ≈ 0.78, 37 contracts); Hull's crude-oil futures put
(p ≈ 1.12); Black's model equals Black-Scholes on $F_0e^{-rT}$; put-call parity $c - p = (F_0-K)e^{-rT}$;
slide 2 hand calculation (80% swapped at \$2.50: \$2.80 at \$4.00, \$2.40 at \$2.00); a full hedge
pays $F_0 + b_T$; a collar with both strikes at $F_0$ equals the futures hedge.
"""
    )

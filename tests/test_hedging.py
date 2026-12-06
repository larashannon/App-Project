"""Checks for the fuel hedging formulas against numbers worked out independently.

Every test names where its expected number comes from: a Hull example, a hand calculation
(shown in the comment), our presentation, or a financial identity that must hold whatever
the code does.

TEAM, PLEASE CHECK: the two Hull examples below were supplied by an AI assistant, not copied from
our book. Before the demo, look them up in our edition of Hull and write the page or example
number here. If a number differs, change the test, not the code, then see what fails.
"""
from math import exp

import numpy as np
import pytest

from pricing import (
    GALLONS_PER_CONTRACT,
    black76_call,
    black76_put,
    bs_call,
    cost_call_cap,
    cost_collar,
    cost_futures,
    cost_unhedged,
    estimate_hedge_inputs,
    hedge_effectiveness,
    hedged_std,
    min_variance_hedge_ratio,
    optimal_contracts,
)

# ---------------------------------------------------------------------------
# 1. Hedge ratio: Hull, Ch. 3, cross-hedging example (an airline hedging jet fuel with
#    heating-oil futures). Hull 8th ed. Global, Example 3.3, p. 59 in our edition: sigma_F = 0.0313, sigma_S = 0.0263,
#    rho = 0.928, 2,000,000 gallons, 42,000 gallons per contract -> h* = 0.78, 37 contracts.
# ---------------------------------------------------------------------------
SIGMA_F, SIGMA_S, RHO, GALLONS = 0.0313, 0.0263, 0.928, 2_000_000


def test_hedge_ratio_matches_hull_airline_example():
    assert min_variance_hedge_ratio(SIGMA_S, SIGMA_F, RHO) == pytest.approx(0.78, abs=0.005)


def test_number_of_contracts_matches_hull_airline_example():
    h = min_variance_hedge_ratio(SIGMA_S, SIGMA_F, RHO)
    assert round(optimal_contracts(h, GALLONS)) == 37


def test_contract_size_is_42000_gallons():
    # NYMEX heating oil / NY Harbor ULSD contract specification (CME Group)
    assert GALLONS_PER_CONTRACT == 42_000


def test_hedge_ratio_equals_regression_slope():
    # Another method: h* is also the slope of a regression of dS on dF (Hull, Ch. 3).
    rng = np.random.default_rng(0)
    dF = rng.normal(0, 0.03, 2000)
    dS = 0.8 * dF + rng.normal(0, 0.01, 2000)
    spot, fut = np.cumsum(np.r_[2.5, dS]), np.cumsum(np.r_[2.4, dF])
    est = estimate_hedge_inputs(spot, fut)
    h = min_variance_hedge_ratio(est["sigma_s"], est["sigma_f"], est["rho"])
    slope = np.polyfit(dF, dS, 1)[0]
    assert h == pytest.approx(slope, rel=1e-9)


def test_estimate_recovers_known_inputs():
    # Hand-built data: futures changes are exactly twice the spot changes,
    # so rho = 1 and sigma_F = 2 * sigma_S, which gives h* = 0.5.
    dS = np.array([0.10, -0.05, 0.02, 0.07, -0.03])
    spot = np.cumsum(np.r_[2.00, dS])
    fut = np.cumsum(np.r_[2.10, 2 * dS])
    est = estimate_hedge_inputs(spot, fut)
    assert est["rho"] == pytest.approx(1.0)
    assert est["sigma_f"] == pytest.approx(2 * est["sigma_s"])
    assert min_variance_hedge_ratio(est["sigma_s"], est["sigma_f"], est["rho"]) == pytest.approx(0.5)
    assert est["n_changes"] == 5


def test_hedge_effectiveness_and_hedged_risk():
    # Hand calculation: 0.928^2 = 0.861; 0.0263 * sqrt(1 - 0.861) = 0.0098
    assert hedge_effectiveness(RHO) == pytest.approx(0.861, abs=0.001)
    assert hedged_std(SIGMA_S, RHO) == pytest.approx(0.0098, abs=0.0001)


def test_perfect_correlation_removes_all_risk():
    assert hedged_std(0.05, 1.0) == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# 2. Black's model for options on futures (Hull, Ch. 17 in our edition)
# ---------------------------------------------------------------------------
def test_black76_put_matches_hull_crude_oil_example():
    # Hull 8th ed. Global, Example 17.6, p.371 in our edition: European put on crude oil futures,
    # F0 = 20, K = 20, r = 9%, sigma = 25%, T = 4 months -> p = 1.12
    assert black76_put(20, 20, 0.09, 0.25, 4 / 12) == pytest.approx(1.12, abs=0.005)


def test_black76_equals_black_scholes_with_discounted_futures():
    # Another method: Black's call = Black-Scholes call on S = F e^(-rT).
    # bs_call is itself checked against Hull's Ch. 15 example in test_pricing.py.
    F, K, r, sigma, T = 2.50, 2.75, 0.04, 0.35, 0.5
    assert black76_call(F, K, r, sigma, T) == pytest.approx(bs_call(F * exp(-r * T), K, r, sigma, T), abs=1e-12)


@pytest.mark.parametrize("K", [2.00, 2.50, 3.00])
def test_black76_put_call_parity(K):
    # Put-call parity for futures options: c - p = (F - K) e^(-rT)
    F, r, sigma, T = 2.50, 0.04, 0.35, 0.5
    lhs = black76_call(F, K, r, sigma, T) - black76_put(F, K, r, sigma, T)
    assert lhs == pytest.approx((F - K) * exp(-r * T), abs=1e-12)


def test_black76_rejects_bad_inputs():
    for bad in [(-2.5, 2.5, 0.04, 0.35, 0.5), (2.5, 2.5, 0.04, 0.0, 0.5), (2.5, 2.5, 0.04, 0.35, 0.0)]:
        with pytest.raises(ValueError):
            black76_call(*bad)


# ---------------------------------------------------------------------------
# 3. Effective fuel cost
# ---------------------------------------------------------------------------
def test_presentation_slide2_eighty_percent_swapped():
    # Our presentation, slide 2: 80% swapped at $2.50, no basis.
    # By hand: market $4.00 -> 0.2 * 4.00 + 0.8 * 2.50 = $2.80; market $2.00 -> 0.4 + 2.0 = $2.40
    assert cost_futures(4.00, F0=2.50, h=0.8) == pytest.approx(2.80)
    assert cost_futures(2.00, F0=2.50, h=0.8) == pytest.approx(2.40)


def test_full_hedge_leaves_only_basis_risk():
    # Hull, Ch. 3: with a full hedge the price paid is F1 + b2, whatever the spot price does.
    S_T = np.linspace(1.5, 5.0, 8)
    for b_T in [-0.10, 0.0, 0.35]:
        assert np.allclose(cost_futures(S_T, F0=2.50, h=1.0, basis_T=b_T), 2.50 + b_T)


def test_zero_hedge_equals_unhedged():
    S_T = np.linspace(1.5, 5.0, 8)
    args = dict(F0=2.5, r=0.04, sigma=0.35, T=0.5, h=0.0)
    assert np.allclose(cost_futures(S_T, F0=2.5, h=0.0), cost_unhedged(S_T))
    assert np.allclose(cost_call_cap(S_T, K=2.75, **args), cost_unhedged(S_T))
    assert np.allclose(cost_collar(S_T, K_floor=2.25, K_cap=2.75, **args), cost_unhedged(S_T))


def test_call_caps_the_cost():
    # With h = 1 and no basis, the cost can never exceed K + premium carried forward.
    F0, K, r, sigma, T = 2.50, 2.75, 0.04, 0.35, 0.5
    cap = K + black76_call(F0, K, r, sigma, T) * exp(r * T)
    costs = cost_call_cap(np.linspace(1.0, 8.0, 50), F0, K, r, sigma, T, h=1.0)
    assert costs.max() == pytest.approx(cap)
    assert (costs <= cap + 1e-12).all()


def test_collar_with_both_strikes_at_futures_price_equals_futures_hedge():
    # No-arbitrage check: long call + short put at K = F0 is a synthetic long futures
    # position, and it costs nothing (c = p when K = F0), so it must match the futures hedge.
    S_T = np.linspace(1.5, 5.0, 8)
    collar = cost_collar(S_T, 2.50, 2.50, 2.50, 0.04, 0.35, 0.5, h=0.8, basis_T=0.2)
    assert np.allclose(collar, cost_futures(S_T, F0=2.50, h=0.8, basis_T=0.2))


def test_collar_cost_stays_in_band_without_basis():
    F0, Kf, Kc, r, sigma, T = 2.50, 2.25, 2.75, 0.04, 0.35, 0.5
    fv_net = (black76_call(F0, Kc, r, sigma, T) - black76_put(F0, Kf, r, sigma, T)) * exp(r * T)
    costs = cost_collar(np.linspace(1.0, 6.0, 101), F0, Kf, Kc, r, sigma, T, h=1.0)
    assert costs.min() == pytest.approx(Kf + fv_net)
    assert costs.max() == pytest.approx(Kc + fv_net)


def test_invalid_inputs_are_rejected():
    with pytest.raises(ValueError):
        min_variance_hedge_ratio(0.03, 0.03, 1.5)  # rho above 1
    with pytest.raises(ValueError):
        min_variance_hedge_ratio(0.03, 0.0, 0.9)  # zero futures volatility
    with pytest.raises(ValueError):
        optimal_contracts(0.8, -100)  # negative gallons
    with pytest.raises(ValueError):
        cost_futures(3.0, 2.5, h=-0.5)  # negative hedge ratio
    with pytest.raises(ValueError):
        cost_collar(3.0, 2.5, 2.9, 2.6, 0.04, 0.35, 0.5, h=1.0)  # floor above cap
    with pytest.raises(ValueError):
        estimate_hedge_inputs([2.0, 2.1], [2.0, 2.1])  # too few prices
    with pytest.raises(ValueError):
        estimate_hedge_inputs([2.0, np.nan, 2.2], [2.0, 2.1, 2.2])  # missing value

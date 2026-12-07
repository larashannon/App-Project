"""Checks for the "Risk left after hedging" chart.

Critic review, 2026-12-06: the chart only ran from h = 0 to 1.5, so when h* was above 1.5 the
dashed line fell off the chart and the curve's lowest point was not the true minimum.
"""
import numpy as np
import pytest

from pricing import hedge_ratio_grid, hedged_std, hedged_std_at, min_variance_hedge_ratio

# Hull, Ch. 3 airline example (checked in our textbook; see test_hedging.py)
SIGMA_F, SIGMA_S, RHO = 0.0313, 0.0263, 0.928


@pytest.mark.parametrize("sigma_s, sigma_f, rho", [
    (0.0263, 0.0313, 0.928),   # Hull's example, h* = 0.78
    (0.2791, 0.2465, 0.927),   # our EIA data, h* = 1.05
    (0.30, 0.10, 0.90),        # h* = 2.7, beyond the old 1.5 limit
    (0.05, 0.05, -0.40),       # negative correlation, h* = -0.4
])
def test_risk_chart_minimum_is_h_star(sigma_s, sigma_f, rho):
    h_star = min_variance_hedge_ratio(sigma_s, sigma_f, rho)
    grid = hedge_ratio_grid(h_star)
    assert grid.min() <= h_star <= grid.max()
    sd = hedged_std_at(grid, sigma_s, sigma_f, rho)
    assert grid[np.argmin(sd)] == pytest.approx(h_star)


def test_risk_curve_at_h_star_matches_closed_form():
    # Two formulas for the same number: sqrt(sS^2 + h^2 sF^2 - 2 h rho sS sF) at h* equals sS sqrt(1 - rho^2)
    h_star = min_variance_hedge_ratio(SIGMA_S, SIGMA_F, RHO)
    assert hedged_std_at(h_star, SIGMA_S, SIGMA_F, RHO) == pytest.approx(hedged_std(SIGMA_S, RHO))


def test_risk_curve_at_zero_is_unhedged_risk():
    # No hedge: the risk left is all of the jet fuel price risk, sigma_S.
    assert hedged_std_at(0.0, SIGMA_S, SIGMA_F, RHO) == pytest.approx(SIGMA_S)

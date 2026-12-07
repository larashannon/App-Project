"""Formulas for the airline fuel hedging app.

Keep this file free of Streamlit code so every function can be tested with pytest.

Units used throughout
- Prices (jet fuel, heating-oil futures, strikes, premiums, basis): dollars per gallon.
- Quantities: gallons. One NYMEX heating-oil (NY Harbor ULSD) futures contract = 42,000 gallons.
- r and sigma: annual decimals (0.05, not 5). T: years.
- Basis b = jet fuel spot price - heating-oil futures price (Hull's definition: spot - futures).
"""
from math import erf, exp, log, sqrt

import numpy as np

GALLONS_PER_CONTRACT = 42_000  # NYMEX heating oil / NY Harbor ULSD futures contract size


# ---------------------------------------------------------------------------
# Option pricing
# ---------------------------------------------------------------------------
def norm_cdf(x: float) -> float:
    """Standard normal cumulative distribution function N(x)."""
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


def bs_d1_d2(S: float, K: float, r: float, sigma: float, T: float) -> tuple[float, float]:
    """Black-Scholes-Merton d1 and d2 (no dividends)."""
    if S <= 0 or K <= 0 or sigma <= 0 or T <= 0:
        raise ValueError("S, K, sigma and T must be positive")
    d1 = (log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrt(T))
    return d1, d1 - sigma * sqrt(T)


def bs_call(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """European call price under Black-Scholes-Merton (no dividends). Kept from the template;
    the tests use it as a second method to check Black's model."""
    d1, d2 = bs_d1_d2(S, K, r, sigma, T)
    return S * norm_cdf(d1) - K * exp(-r * T) * norm_cdf(d2)


def bs_put(S: float, K: float, r: float, sigma: float, T: float) -> float:
    """European put price under Black-Scholes-Merton (no dividends)."""
    d1, d2 = bs_d1_d2(S, K, r, sigma, T)
    return K * exp(-r * T) * norm_cdf(-d2) - S * norm_cdf(-d1)


def _black76_d1_d2(F: float, K: float, sigma: float, T: float) -> tuple[float, float]:
    if F <= 0 or K <= 0 or sigma <= 0 or T <= 0:
        raise ValueError("F, K, sigma and T must be positive")
    d1 = (log(F / K) + 0.5 * sigma**2 * T) / (sigma * sqrt(T))
    return d1, d1 - sigma * sqrt(T)


def black76_call(F: float, K: float, r: float, sigma: float, T: float) -> float:
    """European call on a futures contract, Black's model (Hull, Ch. 18).

    F: futures price today ($/gal), K: strike ($/gal), r: risk-free rate (annual decimal),
    sigma: futures price volatility (annual decimal), T: years to option expiry.
    Returns the premium in $/gal, paid today.
    """
    d1, d2 = _black76_d1_d2(F, K, sigma, T)
    return exp(-r * T) * (F * norm_cdf(d1) - K * norm_cdf(d2))


def black76_put(F: float, K: float, r: float, sigma: float, T: float) -> float:
    """European put on a futures contract, Black's model (Hull, Ch. 18). Same units as the call."""
    d1, d2 = _black76_d1_d2(F, K, sigma, T)
    return exp(-r * T) * (K * norm_cdf(-d2) - F * norm_cdf(-d1))


# ---------------------------------------------------------------------------
# Hedge ratio (Hull, Ch. 3: cross hedging)
# ---------------------------------------------------------------------------
def min_variance_hedge_ratio(sigma_s: float, sigma_f: float, rho: float) -> float:
    """Minimum-variance hedge ratio h* = rho * sigma_S / sigma_F (Hull, Ch. 3).

    sigma_s: std. dev. of changes in the jet fuel spot price over the hedge horizon ($/gal).
    sigma_f: std. dev. of changes in the futures price over the same horizon ($/gal).
    rho: correlation between the two changes (between -1 and 1).
    """
    if sigma_s <= 0 or sigma_f <= 0:
        raise ValueError("sigma_s and sigma_f must be positive")
    if not -1.0 <= rho <= 1.0:
        raise ValueError("rho must be between -1 and 1")
    return rho * sigma_s / sigma_f


def optimal_contracts(h: float, gallons: float, contract_size: float = GALLONS_PER_CONTRACT) -> float:
    """Number of futures contracts N* = h * Q_A / Q_F (Hull, Ch. 3), before rounding.

    h: hedge ratio, gallons: Q_A, the exposure being hedged, contract_size: Q_F, gallons per contract.
    """
    if gallons <= 0 or contract_size <= 0:
        raise ValueError("gallons and contract_size must be positive")
    if h < 0:
        raise ValueError("the hedge ratio must not be negative")
    return h * gallons / contract_size


def hedge_effectiveness(rho: float) -> float:
    """Share of the variance removed by the minimum-variance hedge: rho squared (Hull, Ch. 3)."""
    if not -1.0 <= rho <= 1.0:
        raise ValueError("rho must be between -1 and 1")
    return rho**2


def hedged_std(sigma_s: float, rho: float) -> float:
    """Std. dev. of the hedged cost per gallon when h = h*: sigma_S * sqrt(1 - rho^2).

    Follows from Var(dS - h* dF) = sigma_S^2 (1 - rho^2). Units: $/gal, same horizon as sigma_s.
    """
    if sigma_s <= 0:
        raise ValueError("sigma_s must be positive")
    return sigma_s * sqrt(1.0 - hedge_effectiveness(rho))


def hedged_std_at(h, sigma_s: float, sigma_f: float, rho: float):
    """Std. dev. of the hedged cost per gallon for hedge ratio h ($/gal):
    sqrt(sigma_S^2 + h^2 sigma_F^2 - 2 h rho sigma_S sigma_F). Works on a number or an array of h."""
    h = np.asarray(h, dtype=float)
    var = sigma_s**2 + h**2 * sigma_f**2 - 2 * h * rho * sigma_s * sigma_f
    return np.sqrt(np.maximum(var, 0.0))


def hedge_ratio_grid(h_star: float, n: int = 121) -> np.ndarray:
    """Hedge ratios to plot: from min(0, 1.25 h*) to max(1.5, 1.25 h*), always including h* itself,
    so the chart's lowest point is the true minimum (critic review, 2026-12-06)."""
    lo, hi = min(0.0, 1.25 * h_star), max(1.5, 1.25 * h_star)
    return np.unique(np.r_[np.linspace(lo, hi, n), h_star])


def check_monthly_prices(dates, spot, futures, min_months: int = 24) -> None:
    """Reject a price file that would give a misleading hedge-ratio estimate.

    dates: observation dates; spot, futures: prices in $/gal. Raises ValueError if any value is
    missing, a date repeats, dates are out of order, rows are not about one month apart
    (25-35 days), a price is not positive, or there are fewer than min_months rows.
    """
    dates = np.asarray(dates, dtype="datetime64[D]")
    spot = np.asarray(spot, dtype=float)
    futures = np.asarray(futures, dtype=float)
    if not len(dates) == len(spot) == len(futures):
        raise ValueError("dates, spot and futures must have the same length")
    if len(dates) < min_months:
        raise ValueError(f"need at least {min_months} monthly rows, got {len(dates)}")
    if np.isnat(dates).any() or np.isnan(spot).any() or np.isnan(futures).any():
        raise ValueError("the file has missing dates or prices")
    if len(np.unique(dates)) != len(dates):
        raise ValueError("the file has duplicate dates")
    gaps = np.diff(dates).astype(int)
    if (gaps <= 0).any():
        raise ValueError("dates must be in increasing order")
    if (gaps < 25).any() or (gaps > 35).any():
        raise ValueError("rows must be one month apart (a month is missing or repeated)")
    if (spot <= 0).any() or (futures <= 0).any():
        raise ValueError("prices must be positive")


def estimate_hedge_inputs(spot: np.ndarray, futures: np.ndarray) -> dict:
    """Estimate sigma_S, sigma_F and rho from two aligned price series ($/gal).

    Uses changes from one row to the next, so the horizon is the data's frequency
    (monthly data -> one-month changes). Returns a dict with sigma_s, sigma_f, rho, n_changes.
    """
    spot = np.asarray(spot, dtype=float)
    futures = np.asarray(futures, dtype=float)
    if spot.shape != futures.shape or spot.ndim != 1:
        raise ValueError("spot and futures must be 1-D series of the same length")
    if len(spot) < 3:
        raise ValueError("need at least 3 prices (2 changes)")
    if np.isnan(spot).any() or np.isnan(futures).any():
        raise ValueError("remove missing values before estimating")
    ds, df = np.diff(spot), np.diff(futures)
    sigma_s, sigma_f = ds.std(ddof=1), df.std(ddof=1)
    if sigma_s == 0 or sigma_f == 0:
        raise ValueError("a series does not change; cannot estimate")
    rho = float(np.corrcoef(ds, df)[0, 1])
    return {"sigma_s": float(sigma_s), "sigma_f": float(sigma_f), "rho": rho, "n_changes": len(ds)}


# ---------------------------------------------------------------------------
# Effective fuel cost at the purchase date, per gallon
# ---------------------------------------------------------------------------
# The airline buys jet fuel at S_T on the purchase date and closes its hedge then.
# The hedge is on heating-oil futures (or options on them), so its payoff depends on
# F_T = S_T - b_T, where b_T is the basis (jet minus heating oil) at the purchase date.
# Option premiums are paid today and carried to the purchase date at the risk-free rate.

def _check_common(h: float, T: float, r: float) -> None:
    if h < 0:
        raise ValueError("the hedge ratio must not be negative")
    if T <= 0:
        raise ValueError("T must be positive")


def futures_price_at_purchase(S_T, basis_T):
    """F_T = S_T - b_T. Works on numbers or numpy arrays ($/gal)."""
    return np.asarray(S_T, dtype=float) - basis_T


def cost_unhedged(S_T):
    """Unhedged: the airline pays the market price, S_T ($/gal)."""
    return np.asarray(S_T, dtype=float)


def cost_futures(S_T, F0: float, h: float, basis_T: float = 0.0):
    """Long h futures per gallon at F0, closed at F_T: cost = S_T - h * (F_T - F0).

    With h = 1 this is F0 + b_T (Hull, Ch. 3: price paid = F1 + b2), so only basis risk remains.
    A fixed-price swap gives the same per-gallon result if it settles on the same index.
    Ignores daily settlement (marking to market) and the interest on margin.
    """
    if h < 0:
        raise ValueError("the hedge ratio must not be negative")
    F_T = futures_price_at_purchase(S_T, basis_T)
    return np.asarray(S_T, dtype=float) - h * (F_T - F0)


def cost_call_cap(S_T, F0: float, K: float, r: float, sigma: float, T: float, h: float,
                  basis_T: float = 0.0):
    """Long h calls on futures with strike K: cost = S_T - h*max(F_T - K, 0) + h*c*e^(rT).

    c is Black's call premium today; e^(rT) carries it to the purchase date.
    """
    _check_common(h, T, r)
    c = black76_call(F0, K, r, sigma, T)
    F_T = futures_price_at_purchase(S_T, basis_T)
    return np.asarray(S_T, dtype=float) - h * np.maximum(F_T - K, 0.0) + h * c * exp(r * T)


def cost_collar(S_T, F0: float, K_floor: float, K_cap: float, r: float, sigma: float, T: float,
                h: float, basis_T: float = 0.0):
    """Long a call at K_cap and short a put at K_floor, on h gallons of futures per gallon.

    cost = S_T - h*[max(F_T - K_cap, 0) - max(K_floor - F_T, 0)] + h*(c - p)*e^(rT).
    With no basis change, the cost stays between about K_floor and K_cap (plus the net premium).
    """
    _check_common(h, T, r)
    if K_floor > K_cap:
        raise ValueError("the floor strike must not be above the cap strike")
    net_premium = black76_call(F0, K_cap, r, sigma, T) - black76_put(F0, K_floor, r, sigma, T)
    F_T = futures_price_at_purchase(S_T, basis_T)
    payoff = np.maximum(F_T - K_cap, 0.0) - np.maximum(K_floor - F_T, 0.0)
    return np.asarray(S_T, dtype=float) - h * payoff + h * net_premium * exp(r * T)

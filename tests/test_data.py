"""Checks on the dated data snapshot(s) in data/ and on the data validation.

Critic review, 2026-12-06: the snapshot had no tests, and the app silently dropped missing rows
and kept duplicate dates. These tests cover both.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pricing import check_monthly_prices, estimate_hedge_inputs, min_variance_hedge_ratio

DATA_FILES = sorted((Path(__file__).parent.parent / "data").glob("*.csv"))


# ---------------------------------------------------------------------------
# 1. The validation rejects files that would give a misleading estimate
# ---------------------------------------------------------------------------
def _good(n=36):
    dates = pd.date_range("2021-01-15", periods=n, freq="MS") + pd.Timedelta(days=14)
    rng = np.random.default_rng(3)
    fut = 2.5 + np.cumsum(rng.normal(0, 0.1, n))
    return dates, fut + 0.05, fut


def test_good_monthly_data_passes():
    check_monthly_prices(*_good())


def test_missing_price_is_rejected():
    d, s, f = _good()
    s[5] = np.nan
    with pytest.raises(ValueError, match="missing"):
        check_monthly_prices(d, s, f)


def test_duplicate_date_is_rejected():
    d, s, f = _good()
    d = d.insert(6, d[5])
    s, f = np.insert(s, 6, s[5]), np.insert(f, 6, f[5])
    with pytest.raises(ValueError, match="duplicate"):
        check_monthly_prices(d, s, f)


def test_missing_month_is_rejected():
    # Dropping a row would turn a two-month change into a "monthly" change.
    d, s, f = _good()
    keep = np.arange(len(d)) != 10
    with pytest.raises(ValueError, match="one month apart"):
        check_monthly_prices(d[keep], s[keep], f[keep])


def test_unsorted_dates_are_rejected():
    d, s, f = _good()
    with pytest.raises(ValueError, match="increasing"):
        check_monthly_prices(d[::-1], s[::-1], f[::-1])


def test_too_few_months_are_rejected():
    with pytest.raises(ValueError, match="at least"):
        check_monthly_prices(*_good(n=12))


def test_non_positive_price_is_rejected():
    d, s, f = _good()
    f[3] = 0.0
    with pytest.raises(ValueError, match="positive"):
        check_monthly_prices(d, s, f)


# ---------------------------------------------------------------------------
# 2. The data snapshot itself
# ---------------------------------------------------------------------------
def test_there_is_a_data_snapshot():
    assert DATA_FILES, "add the dated EIA file to data/"


@pytest.mark.parametrize("path", DATA_FILES, ids=lambda p: p.name)
def test_snapshot_name_is_source_and_date(path):
    # AGENTS.md convention: <source>_<YYYY-MM-DD>.csv
    assert re.fullmatch(r"[a-z0-9_-]+_\d{4}-\d{2}-\d{2}\.csv", path.name)


@pytest.mark.parametrize("path", DATA_FILES, ids=lambda p: p.name)
def test_snapshot_is_clean_monthly_data(path):
    df = pd.read_csv(path, parse_dates=["date"])
    assert list(df.columns) == ["date", "jet_spot", "ho_futures"]
    check_monthly_prices(df["date"], df["jet_spot"], df["ho_futures"])


@pytest.mark.parametrize("path", DATA_FILES, ids=lambda p: p.name)
def test_snapshot_prices_are_plausible(path):
    # $/gal, not $/barrel (which would be 42 times larger) or cents.
    # US jet fuel and heating oil have stayed between about $0.50 and $6 per gallon since 2000.
    df = pd.read_csv(path)
    for col in ["jet_spot", "ho_futures"]:
        assert df[col].between(0.3, 8.0).all(), f"{col} outside $0.30-$8.00/gal: check the units"


@pytest.mark.parametrize("path", DATA_FILES, ids=lambda p: p.name)
def test_snapshot_hedge_ratio_equals_regression_slope(path):
    # Another method on the real data: h* = slope of the regression of dS on dF (Hull, Ch. 3).
    df = pd.read_csv(path)
    est = estimate_hedge_inputs(df["jet_spot"].to_numpy(), df["ho_futures"].to_numpy())
    h = min_variance_hedge_ratio(est["sigma_s"], est["sigma_f"], est["rho"])
    slope = np.polyfit(np.diff(df["ho_futures"]), np.diff(df["jet_spot"]), 1)[0]
    assert h == pytest.approx(slope, rel=1e-9)
    assert 0 < est["rho"] <= 1, "jet fuel and heating oil should move together"

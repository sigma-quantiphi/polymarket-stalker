"""Tests for the analysis module."""

import pandas as pd
import pytest

from stalker.analysis import (
    compute_pnl_by_market,
    compute_win_rate,
    analyze_position_sizing,
    compute_summary,
    compare_traders,
)


@pytest.fixture
def sample_trades():
    return pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=10, freq="h"),
        "market": ["Market A"] * 5 + ["Market B"] * 5,
        "side": ["BUY"] * 3 + ["SELL"] * 2 + ["BUY"] * 3 + ["SELL"] * 2,
        "size": [100, 200, 150, 100, 200, 50, 75, 100, 50, 75],
        "price": [0.5, 0.6, 0.55, 0.7, 0.65, 0.3, 0.35, 0.4, 0.5, 0.45],
    })


@pytest.fixture
def sample_closed_positions():
    return pd.DataFrame({
        "title": ["Market A", "Market B", "Market C", "Market D"],
        "cashPnl": [100.0, -50.0, 200.0, -25.0],
        "initialValue": [500.0, 300.0, 400.0, 200.0],
    })


@pytest.fixture
def sample_positions():
    return pd.DataFrame({
        "title": ["Market E", "Market F"],
        "size": [100, 200],
        "currentValue": [150, 180],
    })


def test_compute_win_rate(sample_closed_positions):
    result = compute_win_rate(sample_closed_positions)
    assert result["wins"] == 2
    assert result["losses"] == 2
    assert result["total"] == 4
    assert result["win_rate"] == 50.0


def test_compute_win_rate_empty():
    result = compute_win_rate(pd.DataFrame())
    assert result["total"] == 0
    assert result["win_rate"] == 0.0


def test_analyze_position_sizing(sample_trades):
    result = analyze_position_sizing(sample_trades)
    assert "mean" in result
    assert "total_volume" in result
    assert result["trade_count"] == 10


def test_compute_summary(sample_trades, sample_positions, sample_closed_positions):
    result = compute_summary(sample_trades, sample_positions, sample_closed_positions)
    assert result["total_trades"] == 10
    assert result["open_positions"] == 2
    assert result["closed_positions"] == 4
    assert result["win_rate"] == 50.0


def test_compare_traders():
    summaries = {
        "Trader A": {"total_pnl": 100, "win_rate": 60},
        "Trader B": {"total_pnl": -50, "win_rate": 40},
    }
    result = compare_traders(summaries)
    assert len(result) == 2
    assert "Trader A" in result.index
    assert "Trader B" in result.index


def test_compare_traders_empty():
    result = compare_traders({})
    assert result.empty


def test_compute_pnl_by_market_empty():
    result = compute_pnl_by_market(pd.DataFrame(), pd.DataFrame())
    assert result.empty

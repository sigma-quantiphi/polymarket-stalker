"""Quantitative analysis of Polymarket trader strategies."""

from __future__ import annotations

import pandas as pd


def compute_pnl_by_market(
    trades: pd.DataFrame, closed_positions: pd.DataFrame
) -> pd.DataFrame:
    """Compute realized PnL grouped by market/condition."""
    if closed_positions.empty:
        return pd.DataFrame(columns=["market", "pnl", "invested", "return_pct"])

    cols = {}
    # Detect column names (API may return different casing)
    for c in closed_positions.columns:
        cl = c.lower()
        if "title" in cl or "question" in cl:
            cols["market"] = c
        elif "cashpnl" in cl or "cash_pnl" in cl or "pnl" in cl:
            cols["pnl"] = c
        elif "initialvalue" in cl or "initial_value" in cl or "invested" in cl:
            cols["invested"] = c

    if "pnl" not in cols:
        return pd.DataFrame(columns=["market", "pnl", "invested", "return_pct"])

    result = closed_positions.copy()
    result["market"] = result.get(cols.get("market", ""), "Unknown")
    result["pnl"] = pd.to_numeric(result[cols["pnl"]], errors="coerce").fillna(0)

    if "invested" in cols:
        result["invested"] = pd.to_numeric(result[cols["invested"]], errors="coerce").fillna(0)
        result["return_pct"] = (result["pnl"] / result["invested"].replace(0, float("nan"))) * 100
    else:
        result["invested"] = 0
        result["return_pct"] = 0

    return (
        result.groupby("market")
        .agg(pnl=("pnl", "sum"), invested=("invested", "sum"))
        .assign(return_pct=lambda df: (df["pnl"] / df["invested"].replace(0, float("nan"))) * 100)
        .sort_values("pnl", ascending=False)
        .reset_index()
    )


def compute_win_rate(closed_positions: pd.DataFrame) -> dict:
    """Compute win/loss ratio from closed positions."""
    if closed_positions.empty:
        return {"wins": 0, "losses": 0, "total": 0, "win_rate": 0.0}

    pnl_col = None
    for c in closed_positions.columns:
        if "pnl" in c.lower():
            pnl_col = c
            break

    if pnl_col is None:
        return {"wins": 0, "losses": 0, "total": 0, "win_rate": 0.0}

    pnl = pd.to_numeric(closed_positions[pnl_col], errors="coerce").fillna(0)
    wins = int((pnl > 0).sum())
    losses = int((pnl < 0).sum())
    total = wins + losses

    return {
        "wins": wins,
        "losses": losses,
        "total": total,
        "win_rate": round(wins / total * 100, 1) if total > 0 else 0.0,
    }


def analyze_timing(trades: pd.DataFrame) -> pd.DataFrame:
    """Analyze trade timing patterns — when trades happen (hour of day, day of week)."""
    if trades.empty:
        return pd.DataFrame()

    ts_col = None
    for c in trades.columns:
        cl = c.lower()
        if "timestamp" in cl or "created" in cl or "time" in cl:
            ts_col = c
            break

    if ts_col is None:
        return pd.DataFrame()

    df = trades.copy()
    df["_ts"] = pd.to_datetime(df[ts_col], errors="coerce")
    df = df.dropna(subset=["_ts"])

    df["hour"] = df["_ts"].dt.hour
    df["day_of_week"] = df["_ts"].dt.day_name()
    df["date"] = df["_ts"].dt.date

    hourly = df.groupby("hour").size().rename("trade_count").reset_index()
    daily = df.groupby("day_of_week").size().rename("trade_count").reset_index()

    return {
        "hourly": hourly,
        "daily": daily,
        "trades_per_day": df.groupby("date").size().describe().to_dict(),
    }


def analyze_position_sizing(trades: pd.DataFrame) -> dict:
    """Analyze position sizing distribution."""
    if trades.empty:
        return {}

    size_col = None
    for c in trades.columns:
        cl = c.lower()
        if "size" in cl or "amount" in cl or "value" in cl:
            size_col = c
            break

    if size_col is None:
        return {}

    sizes = pd.to_numeric(trades[size_col], errors="coerce").dropna()
    if sizes.empty:
        return {}

    return {
        "mean": round(float(sizes.mean()), 2),
        "median": round(float(sizes.median()), 2),
        "std": round(float(sizes.std()), 2),
        "min": round(float(sizes.min()), 2),
        "max": round(float(sizes.max()), 2),
        "total_volume": round(float(sizes.sum()), 2),
        "trade_count": int(len(sizes)),
    }


def analyze_market_selection(
    trades: pd.DataFrame, positions: pd.DataFrame
) -> pd.DataFrame:
    """Analyze what types of markets the trader prefers."""
    # Try to find market/title columns in trades or positions
    for df, name in [(trades, "trades"), (positions, "positions")]:
        if df.empty:
            continue
        for c in df.columns:
            if "title" in c.lower() or "question" in c.lower() or "market" in c.lower():
                counts = df[c].value_counts().head(20).reset_index()
                counts.columns = ["market", "trade_count"]
                return counts

    return pd.DataFrame(columns=["market", "trade_count"])


def compute_summary(
    trades: pd.DataFrame,
    positions: pd.DataFrame,
    closed_positions: pd.DataFrame,
) -> dict:
    """Compute aggregate summary statistics for a trader."""
    summary = {
        "total_trades": len(trades),
        "open_positions": len(positions),
        "closed_positions": len(closed_positions),
    }

    # Win rate
    summary.update(compute_win_rate(closed_positions))

    # Position sizing
    sizing = analyze_position_sizing(trades)
    if sizing:
        summary["total_volume"] = sizing.get("total_volume", 0)
        summary["avg_trade_size"] = sizing.get("mean", 0)

    # Total PnL from closed positions
    for c in closed_positions.columns:
        if "pnl" in c.lower():
            pnl = pd.to_numeric(closed_positions[c], errors="coerce").fillna(0)
            summary["total_pnl"] = round(float(pnl.sum()), 2)
            break

    # Trading period
    for df in [trades, closed_positions]:
        if df.empty:
            continue
        for c in df.columns:
            if "timestamp" in c.lower() or "created" in c.lower() or "time" in c.lower():
                ts = pd.to_datetime(df[c], errors="coerce").dropna()
                if not ts.empty:
                    summary["first_trade"] = str(ts.min())
                    summary["last_trade"] = str(ts.max())
                    summary["active_days"] = (ts.max() - ts.min()).days
                break

    return summary


def compare_traders(summaries: dict[str, dict]) -> pd.DataFrame:
    """Compare multiple traders side by side."""
    if not summaries:
        return pd.DataFrame()
    return pd.DataFrame(summaries).T

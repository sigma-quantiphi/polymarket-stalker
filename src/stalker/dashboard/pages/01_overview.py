"""Overview page — all tracked traders summary."""

import streamlit as st
import pandas as pd

from stalker.analysis import compute_summary
from stalker.dashboard.components import get_storage, get_traders, metric_row, refresh_button
from stalker.fetcher import fetch_all

st.header("Traders Overview")

if refresh_button():
    with st.spinner("Fetching data for all traders..."):
        fetch_all()
    st.cache_data.clear()
    st.rerun()

storage = get_storage()
traders = get_traders()

if not traders:
    st.warning("No traders configured. Edit config.yaml to add addresses.")
    st.stop()

# Build summary for each trader
summaries = {}
for trader in traders:
    addr = trader["address"]
    if not addr:
        continue

    trades = storage.load("trades", addr)
    positions = storage.load("positions", addr)
    closed = storage.load("closed_positions", addr)

    if trades.empty and closed.empty:
        continue

    summaries[trader["label"]] = compute_summary(trades, positions, closed)

if not summaries:
    st.info("No data yet. Click **Refresh Data** to fetch trades.")
    st.stop()

# Summary table
summary_df = pd.DataFrame(summaries).T
summary_df.index.name = "Trader"

# Show key metrics at top
total_pnl = summary_df.get("total_pnl", pd.Series([0])).sum()
total_trades = summary_df.get("total_trades", pd.Series([0])).sum()
avg_win_rate = summary_df.get("win_rate", pd.Series([0])).mean()

metric_row({
    "Total Traders": len(summaries),
    "Combined PnL": f"${total_pnl:,.2f}" if total_pnl else "N/A",
    "Total Trades": f"{int(total_trades):,}",
    "Avg Win Rate": f"{avg_win_rate:.1f}%",
})

st.divider()

# Detailed table
st.subheader("Trader Summary")
display_cols = [
    c for c in ["total_pnl", "win_rate", "total_trades", "total_volume",
                 "open_positions", "closed_positions", "active_days"]
    if c in summary_df.columns
]
st.dataframe(summary_df[display_cols] if display_cols else summary_df, use_container_width=True)

# PnL bar chart
if "total_pnl" in summary_df.columns:
    st.subheader("PnL by Trader")
    st.bar_chart(summary_df["total_pnl"])

"""Trader deep-dive page."""

import streamlit as st
import plotly.express as px
import pandas as pd

from stalker.analysis import (
    compute_pnl_by_market,
    compute_summary,
    compute_win_rate,
    analyze_timing,
    analyze_position_sizing,
    analyze_market_selection,
)
from stalker.dashboard.components import get_storage, trader_selector, metric_row

st.header("Trader Deep Dive")

trader = trader_selector(key="trader_deep_dive")
if not trader or not trader["address"]:
    st.stop()

storage = get_storage()
addr = trader["address"]

trades = storage.load("trades", addr)
positions = storage.load("positions", addr)
closed = storage.load("closed_positions", addr)

if trades.empty and closed.empty:
    st.info(f"No data for {trader['label']}. Fetch data first.")
    st.stop()

# Summary metrics
summary = compute_summary(trades, positions, closed)
metric_row({
    "Total PnL": f"${summary.get('total_pnl', 0):,.2f}",
    "Win Rate": f"{summary.get('win_rate', 0):.1f}%",
    "Total Trades": f"{summary.get('total_trades', 0):,}",
    "Open Positions": summary.get("open_positions", 0),
})

st.divider()

# Tabs for different analyses
tab_pnl, tab_positions, tab_timing, tab_sizing, tab_trades = st.tabs(
    ["PnL Analysis", "Positions", "Timing", "Sizing", "Trade History"]
)

with tab_pnl:
    st.subheader("PnL by Market")
    pnl_df = compute_pnl_by_market(trades, closed)
    if not pnl_df.empty:
        # Top winners
        st.markdown("**Top Winners**")
        winners = pnl_df.head(10)
        fig = px.bar(winners, x="market", y="pnl", color="pnl",
                     color_continuous_scale="RdYlGn", title="Top 10 Winning Markets")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

        # Top losers
        st.markdown("**Top Losers**")
        losers = pnl_df.tail(10)
        fig = px.bar(losers, x="market", y="pnl", color="pnl",
                     color_continuous_scale="RdYlGn", title="Top 10 Losing Markets")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(pnl_df, use_container_width=True)
    else:
        st.info("No PnL data available.")

with tab_positions:
    st.subheader("Open Positions")
    if not positions.empty:
        st.dataframe(positions, use_container_width=True)
    else:
        st.info("No open positions.")

    st.subheader("Closed Positions")
    if not closed.empty:
        st.dataframe(closed, use_container_width=True)
    else:
        st.info("No closed positions.")

with tab_timing:
    st.subheader("Trading Timing Patterns")
    timing = analyze_timing(trades)
    if timing:
        if "hourly" in timing:
            fig = px.bar(timing["hourly"], x="hour", y="trade_count",
                         title="Trades by Hour (UTC)")
            st.plotly_chart(fig, use_container_width=True)

        if "daily" in timing:
            day_order = ["Monday", "Tuesday", "Wednesday", "Thursday",
                         "Friday", "Saturday", "Sunday"]
            daily = timing["daily"]
            daily["day_of_week"] = pd.Categorical(
                daily["day_of_week"], categories=day_order, ordered=True
            )
            daily = daily.sort_values("day_of_week")
            fig = px.bar(daily, x="day_of_week", y="trade_count",
                         title="Trades by Day of Week")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No timing data available.")

with tab_sizing:
    st.subheader("Position Sizing")
    sizing = analyze_position_sizing(trades)
    if sizing:
        metric_row({
            "Avg Size": f"${sizing.get('mean', 0):,.2f}",
            "Median Size": f"${sizing.get('median', 0):,.2f}",
            "Max Size": f"${sizing.get('max', 0):,.2f}",
            "Total Volume": f"${sizing.get('total_volume', 0):,.2f}",
        })

        # Find the size column for histogram
        for c in trades.columns:
            if "size" in c.lower() or "amount" in c.lower():
                sizes = pd.to_numeric(trades[c], errors="coerce").dropna()
                if not sizes.empty:
                    fig = px.histogram(sizes, nbins=50, title="Trade Size Distribution")
                    st.plotly_chart(fig, use_container_width=True)
                break
    else:
        st.info("No sizing data available.")

with tab_trades:
    st.subheader("Trade History")
    if not trades.empty:
        st.dataframe(trades, use_container_width=True, height=600)
    else:
        st.info("No trades.")

    st.subheader("Most Traded Markets")
    market_sel = analyze_market_selection(trades, positions)
    if not market_sel.empty:
        fig = px.bar(market_sel.head(15), x="market", y="trade_count",
                     title="Top 15 Markets by Trade Count")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

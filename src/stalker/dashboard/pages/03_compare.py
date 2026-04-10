"""Compare traders side by side."""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from stalker.analysis import compute_summary, compare_traders
from stalker.dashboard.components import get_storage, get_traders

st.header("Compare Traders")

storage = get_storage()
traders = get_traders()

if not traders:
    st.warning("No traders configured.")
    st.stop()

# Build summaries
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

if len(summaries) < 2:
    st.info("Need at least 2 traders with data to compare. Fetch data first.")
    st.stop()

# Comparison table
comparison = compare_traders(summaries)
st.subheader("Side-by-Side Comparison")
st.dataframe(comparison, use_container_width=True)

st.divider()

# PnL comparison bar chart
if "total_pnl" in comparison.columns:
    st.subheader("Total PnL")
    fig = go.Figure(data=[
        go.Bar(
            x=comparison.index.tolist(),
            y=pd.to_numeric(comparison["total_pnl"], errors="coerce").tolist(),
            marker_color=["green" if v > 0 else "red"
                          for v in pd.to_numeric(comparison["total_pnl"], errors="coerce")],
        )
    ])
    fig.update_layout(yaxis_title="PnL ($)")
    st.plotly_chart(fig, use_container_width=True)

# Win rate comparison
if "win_rate" in comparison.columns:
    st.subheader("Win Rate")
    fig = go.Figure(data=[
        go.Bar(
            x=comparison.index.tolist(),
            y=pd.to_numeric(comparison["win_rate"], errors="coerce").tolist(),
        )
    ])
    fig.update_layout(yaxis_title="Win Rate (%)")
    st.plotly_chart(fig, use_container_width=True)

# Radar chart comparing key metrics
st.subheader("Strategy Profile")
numeric_cols = ["win_rate", "total_trades", "total_volume", "total_pnl", "active_days"]
available_cols = [c for c in numeric_cols if c in comparison.columns]

if len(available_cols) >= 3:
    fig = go.Figure()
    for label in comparison.index:
        values = []
        for c in available_cols:
            col_data = pd.to_numeric(comparison[c], errors="coerce")
            col_max = col_data.max()
            val = float(pd.to_numeric(comparison.loc[label, c], errors="coerce"))
            # Normalize to 0-100 for radar
            values.append(val / col_max * 100 if col_max > 0 else 0)

        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],  # close the polygon
            theta=available_cols + [available_cols[0]],
            name=label,
            fill="toself",
            opacity=0.6,
        ))

    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])))
    st.plotly_chart(fig, use_container_width=True)

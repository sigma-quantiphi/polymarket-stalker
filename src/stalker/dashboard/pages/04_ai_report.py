"""AI-powered strategy analysis page."""

import streamlit as st

from stalker.analysis import (
    compute_pnl_by_market,
    compute_summary,
    analyze_timing,
    analyze_position_sizing,
    analyze_market_selection,
)
from stalker.llm import generate_strategy_report, compare_strategies
from stalker.dashboard.components import get_storage, get_traders, trader_selector

st.header("AI Strategy Report")

storage = get_storage()

# Single trader report
st.subheader("Individual Analysis")
trader = trader_selector(key="ai_report_trader")

if trader and trader["address"]:
    addr = trader["address"]
    trades = storage.load("trades", addr)
    positions = storage.load("positions", addr)
    closed = storage.load("closed_positions", addr)

    if trades.empty and closed.empty:
        st.info(f"No data for {trader['label']}. Fetch data first.")
    else:
        cache_key = f"report_{addr}"

        if st.button("Generate Report", key="gen_single"):
            with st.spinner("Analyzing strategy with Claude..."):
                summary = compute_summary(trades, positions, closed)
                pnl_df = compute_pnl_by_market(trades, closed)
                timing = analyze_timing(trades)
                sizing = analyze_position_sizing(trades)
                market_sel = analyze_market_selection(trades, positions)

                report = generate_strategy_report(
                    trader_label=trader["label"],
                    summary=summary,
                    pnl_by_market=pnl_df,
                    timing=timing,
                    sizing=sizing,
                    market_selection=market_sel,
                )
                st.session_state[cache_key] = report

        if cache_key in st.session_state:
            st.markdown(st.session_state[cache_key])

st.divider()

# Comparative analysis
st.subheader("Comparative Analysis")
st.markdown("Compare strategies across all tracked traders.")

if st.button("Generate Comparison", key="gen_compare"):
    traders = get_traders()
    reports = {}

    for t in traders:
        addr = t["address"]
        if not addr:
            continue
        trades = storage.load("trades", addr)
        positions = storage.load("positions", addr)
        closed = storage.load("closed_positions", addr)
        if trades.empty and closed.empty:
            continue

        cache_key = f"report_{addr}"
        if cache_key in st.session_state:
            reports[t["label"]] = st.session_state[cache_key]
        else:
            with st.spinner(f"Generating report for {t['label']}..."):
                summary = compute_summary(trades, positions, closed)
                pnl_df = compute_pnl_by_market(trades, closed)
                timing = analyze_timing(trades)
                sizing = analyze_position_sizing(trades)
                market_sel = analyze_market_selection(trades, positions)

                report = generate_strategy_report(
                    trader_label=t["label"],
                    summary=summary,
                    pnl_by_market=pnl_df,
                    timing=timing,
                    sizing=sizing,
                    market_selection=market_sel,
                )
                st.session_state[cache_key] = report
                reports[t["label"]] = report

    if len(reports) >= 2:
        with st.spinner("Generating comparative analysis..."):
            comparison = compare_strategies(reports)
            st.session_state["comparison_report"] = comparison
    else:
        st.warning("Need at least 2 traders with data for comparison.")

if "comparison_report" in st.session_state:
    st.markdown(st.session_state["comparison_report"])

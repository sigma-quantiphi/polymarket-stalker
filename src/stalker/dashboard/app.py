"""Polymarket Stalker — Streamlit Dashboard."""

import streamlit as st

st.set_page_config(
    page_title="Polymarket Stalker",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Polymarket Stalker")
st.markdown("Track and analyze profitable Polymarket traders.")

st.markdown("""
### Pages

- **Overview** — Summary of all tracked traders with key metrics
- **Trader Deep Dive** — Detailed analysis of a single trader
- **Compare** — Side-by-side comparison of traders
- **AI Report** — LLM-generated strategy analysis

### Getting Started

1. Ensure data has been fetched: `uv run python -m stalker.fetcher`
2. Navigate to a page using the sidebar
""")

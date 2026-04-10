"""Shared Streamlit components."""

from __future__ import annotations

import streamlit as st

from stalker.config import load_config
from stalker.client import resolve_all_traders
from stalker.storage import Storage


@st.cache_resource
def get_storage() -> Storage:
    config = load_config()
    return Storage(config.settings)


@st.cache_data(ttl=300)
def get_traders() -> list[dict]:
    config = load_config()
    resolved = resolve_all_traders(config)
    return [{"label": t.label, "address": t.address} for t in resolved]


def trader_selector(key: str = "trader_select") -> dict | None:
    """Sidebar trader selector. Returns selected trader dict or None."""
    traders = get_traders()
    if not traders:
        st.sidebar.warning("No traders configured. Check config.yaml.")
        return None

    labels = [t["label"] for t in traders]
    selected = st.sidebar.selectbox("Select Trader", labels, key=key)
    return next((t for t in traders if t["label"] == selected), None)


def metric_row(metrics: dict[str, str | float]) -> None:
    """Display a row of metric cards."""
    cols = st.columns(len(metrics))
    for col, (label, value) in zip(cols, metrics.items()):
        col.metric(label, value)


def refresh_button() -> bool:
    """Data refresh button in sidebar."""
    return st.sidebar.button("Refresh Data", use_container_width=True)

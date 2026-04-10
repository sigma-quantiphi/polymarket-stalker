"""Fetch trade data for tracked Polymarket traders and store in ArcticDB."""

from __future__ import annotations

import logging
import sys

import pandas as pd

from stalker.client import get_client, resolve_all_traders
from stalker.config import load_config
from stalker.storage import Storage

logger = logging.getLogger(__name__)


def fetch_trader(address: str) -> dict[str, pd.DataFrame]:
    """Fetch all data for a single trader. Returns dict of DataFrames."""
    client = get_client()
    data: dict[str, pd.DataFrame] = {}

    logger.info("Fetching trades for %s", address)
    try:
        data["trades"] = client.get_trades_all(user=address)
    except Exception as e:
        logger.error("Failed to fetch trades for %s: %s", address, e)
        data["trades"] = pd.DataFrame()

    logger.info("Fetching activity for %s", address)
    try:
        data["activity"] = client.get_user_activity_all(user=address)
    except Exception as e:
        logger.error("Failed to fetch activity for %s: %s", address, e)
        data["activity"] = pd.DataFrame()

    logger.info("Fetching open positions for %s", address)
    try:
        data["positions"] = client.get_positions_all(user=address)
    except Exception as e:
        logger.error("Failed to fetch positions for %s: %s", address, e)
        data["positions"] = pd.DataFrame()

    logger.info("Fetching closed positions for %s", address)
    try:
        data["closed_positions"] = client.get_closed_positions_all(user=address)
    except Exception as e:
        logger.error("Failed to fetch closed positions for %s: %s", address, e)
        data["closed_positions"] = pd.DataFrame()

    for key, df in data.items():
        if not df.empty:
            logger.info("  %s: %d rows", key, len(df))

    return data


def fetch_and_store(address: str, storage: Storage) -> None:
    """Fetch all data for a trader and save to storage."""
    data = fetch_trader(address)
    for library, df in data.items():
        storage.save(library, address, df)


def fetch_all() -> None:
    """Fetch data for all tracked traders."""
    config = load_config()
    storage = Storage(config.settings)
    traders = resolve_all_traders(config)

    if not traders:
        logger.error("No traders to fetch. Check config.yaml.")
        return

    for trader in traders:
        logger.info("=== Fetching data for %s (%s) ===", trader.label, trader.address)
        fetch_and_store(trader.address, storage)

    logger.info("Done. Fetched data for %d traders.", len(traders))


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    fetch_all()
    sys.exit(0)

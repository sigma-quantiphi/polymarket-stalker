from __future__ import annotations

import logging

from polymarket_pandas import PolymarketPandas

from stalker.config import Config, TrackedTrader

logger = logging.getLogger(__name__)

_client: PolymarketPandas | None = None


def get_client() -> PolymarketPandas:
    global _client
    if _client is None:
        _client = PolymarketPandas()
    return _client


def resolve_username(client: PolymarketPandas, username: str) -> str | None:
    """Resolve a Polymarket username to a wallet address."""
    try:
        result = client.search_markets_events_profiles(q=username)
        profiles = result.get("profiles", [])
        if profiles:
            return profiles[0].get("address")
    except Exception:
        logger.warning("search_markets_events_profiles failed for %s, trying leaderboard", username)

    try:
        lb = client.get_leaderboard_all()
        match = lb[lb["username"].str.lower() == username.lower()]
        if not match.empty:
            return match.iloc[0].get("proxyWallet") or match.iloc[0].get("address")
    except Exception:
        logger.warning("Leaderboard lookup failed for %s", username)

    return None


def resolve_all_traders(config: Config) -> list[TrackedTrader]:
    """Ensure all traders have an address, resolving usernames as needed."""
    client = get_client()
    resolved = []

    for trader in config.traders:
        if trader.address:
            resolved.append(trader)
            continue

        if trader.username:
            address = resolve_username(client, trader.username)
            if address:
                logger.info("Resolved %s -> %s", trader.username, address)
                resolved.append(
                    TrackedTrader(
                        label=trader.label,
                        address=address,
                        username=trader.username,
                    )
                )
            else:
                logger.error("Could not resolve username: %s", trader.username)
        else:
            logger.error("Trader %s has neither address nor username", trader.label)

    return resolved

"""LLM-powered strategy analysis using Claude."""

from __future__ import annotations

import logging

import pandas as pd
from anthropic import Anthropic

from stalker.config import load_config

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-20250514"
MAX_TABLE_ROWS = 30


def _get_anthropic_client() -> Anthropic:
    config = load_config()
    return Anthropic(api_key=config.settings.anthropic_api_key)


def _df_to_md(df: pd.DataFrame, max_rows: int = MAX_TABLE_ROWS) -> str:
    """Convert DataFrame to markdown table, truncated to max_rows."""
    if df.empty:
        return "_No data available._"
    if len(df) > max_rows:
        df = df.head(max_rows)
        return df.to_markdown(index=False) + f"\n\n_... truncated to {max_rows} rows_"
    return df.to_markdown(index=False)


def generate_strategy_report(
    trader_label: str,
    summary: dict,
    pnl_by_market: pd.DataFrame,
    timing: dict,
    sizing: dict,
    market_selection: pd.DataFrame,
) -> str:
    """Generate an LLM strategy analysis report for a single trader."""
    client = _get_anthropic_client()

    # Build the data context
    sections = [f"# Trader: {trader_label}\n"]

    sections.append("## Summary Statistics")
    for k, v in summary.items():
        sections.append(f"- **{k}**: {v}")

    sections.append("\n## PnL by Market (Top Winners & Losers)")
    if not pnl_by_market.empty:
        top_winners = pnl_by_market.head(10)
        top_losers = pnl_by_market.tail(10)
        sections.append("### Top Winners")
        sections.append(_df_to_md(top_winners))
        sections.append("### Top Losers")
        sections.append(_df_to_md(top_losers))
    else:
        sections.append("_No PnL data available._")

    sections.append("\n## Position Sizing")
    if sizing:
        for k, v in sizing.items():
            sections.append(f"- **{k}**: {v}")
    else:
        sections.append("_No sizing data available._")

    sections.append("\n## Timing Patterns")
    if timing:
        if "hourly" in timing:
            sections.append("### Trades by Hour")
            sections.append(_df_to_md(timing["hourly"]))
        if "daily" in timing:
            sections.append("### Trades by Day of Week")
            sections.append(_df_to_md(timing["daily"]))
        if "trades_per_day" in timing:
            sections.append("### Trades per Day Stats")
            for k, v in timing["trades_per_day"].items():
                sections.append(f"- **{k}**: {v}")
    else:
        sections.append("_No timing data available._")

    sections.append("\n## Most Traded Markets")
    sections.append(_df_to_md(market_selection))

    data_context = "\n".join(sections)

    system_prompt = """You are a quantitative analyst specializing in prediction markets.
You analyze Polymarket trading data to identify strategies, patterns, and edge.

Your analysis should cover:
1. **Strategy Overview** — What type of trader is this? (scalper, swing, event-driven, etc.)
2. **Edge Identification** — Where does their alpha come from? Market selection, timing, sizing?
3. **Risk Management** — How do they manage position sizes and losses?
4. **Market Preferences** — What categories/types of markets do they favor?
5. **Timing Patterns** — When do they trade? Any patterns in entry/exit timing?
6. **Replication Playbook** — Concrete, actionable steps to replicate this strategy.

Be specific and data-driven. Reference actual numbers from the data."""

    response = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": f"Analyze this Polymarket trader's strategy based on their data:\n\n{data_context}",
            }
        ],
    )

    return response.content[0].text


def compare_strategies(trader_reports: dict[str, str]) -> str:
    """Generate a comparative analysis across multiple traders."""
    client = _get_anthropic_client()

    context_parts = []
    for label, report in trader_reports.items():
        context_parts.append(f"## {label}\n{report}\n")

    context = "\n---\n".join(context_parts)

    response = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system="""You are a quantitative analyst comparing Polymarket trading strategies.
Compare the traders and identify:
1. Key differences in approach
2. Which strategies are most profitable and why
3. Common patterns across successful traders
4. Recommendations for which strategy to follow and when""",
        messages=[
            {
                "role": "user",
                "content": f"Compare these trader strategy reports:\n\n{context}",
            }
        ],
    )

    return response.content[0].text

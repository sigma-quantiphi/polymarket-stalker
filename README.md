# Polymarket Stalker

Track profitable Polymarket traders, download their trade history, and analyze their strategies using pandas + Claude AI.

## Architecture

- **Data Fetcher** — Scheduled task that pulls trades/positions via [polymarket-pandas](https://github.com/sigma-quantiphi/polymarket-pandas)
- **Storage** — ArcticDB backed by S3 (prod) or LMDB (local dev)
- **Analysis** — Pandas-based quantitative metrics (PnL, win rate, timing, sizing)
- **LLM Reports** — Claude interprets patterns and generates strategy summaries
- **Dashboard** — Streamlit app for interactive exploration
- **Infrastructure** — AWS CDK (ECS Fargate for loader + dashboard, S3 for data)

## Quick Start

```bash
# Install dependencies
uv sync

# Copy and fill in env vars
cp .env.example .env

# Fetch data for all tracked traders
uv run python -m stalker.fetcher

# Launch the dashboard
uv run streamlit run src/stalker/dashboard/app.py
```

## Docker

```bash
docker-compose up dashboard    # Dashboard at http://localhost:8501
docker-compose run loader      # Run data fetch once
```

## Adding Traders

Edit `config.yaml`:

```yaml
traders:
  - address: "0x..."
    label: "My Trader"
  - username: "polymarket_username"
    label: "By Username"
```

## AWS Deployment

```bash
cd infra
pip install -r requirements.txt
cdk bootstrap
cdk deploy --all
```

## Project Structure

```
src/stalker/
  config.py       — Configuration loading
  client.py       — Polymarket API client wrapper
  storage.py      — ArcticDB storage layer
  fetcher.py      — Data fetching pipeline
  analysis.py     — Quantitative analysis
  llm.py          — Claude AI strategy reports
  dashboard/      — Streamlit app
infra/            — AWS CDK stacks
```

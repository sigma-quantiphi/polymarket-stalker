from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config.yaml"


@dataclass
class TrackedTrader:
    label: str
    address: str | None = None
    username: str | None = None


AWS_SECRET_NAME = "polymarket-stalker/prod/secrets"


def _resolve_anthropic_key() -> str:
    """Resolve Anthropic API key from env var or AWS Secrets Manager."""
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if key:
        return key

    # Fall back to AWS Secrets Manager in production
    try:
        from sqphi_trade_kit.secrets import get_aws_secrets

        secrets = get_aws_secrets(AWS_SECRET_NAME)
        return secrets.get("ANTHROPIC_API_KEY", "")
    except Exception:
        return ""


@dataclass
class Settings:
    fetch_interval_hours: int = 6
    lmdb_path: str = "./data"
    s3_bucket: str = "polymarket-stalker-data"
    aws_region: str = "us-east-1"
    storage_backend: str = field(default_factory=lambda: os.getenv("STORAGE_BACKEND", "lmdb"))
    anthropic_api_key: str = field(default_factory=_resolve_anthropic_key)


@dataclass
class Config:
    traders: list[TrackedTrader]
    settings: Settings


def load_config(path: Path = CONFIG_PATH) -> Config:
    raw = yaml.safe_load(path.read_text())

    traders = [
        TrackedTrader(
            label=t["label"],
            address=t.get("address"),
            username=t.get("username"),
        )
        for t in raw.get("traders", [])
    ]

    s = raw.get("settings", {})
    settings = Settings(
        fetch_interval_hours=s.get("fetch_interval_hours", 6),
        lmdb_path=s.get("lmdb_path", "./data"),
        s3_bucket=s.get("s3_bucket", "polymarket-stalker-data"),
        aws_region=s.get("aws_region", "us-east-1"),
    )

    return Config(traders=traders, settings=settings)

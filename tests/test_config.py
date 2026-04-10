"""Tests for the config module."""

import tempfile
from pathlib import Path

from stalker.config import load_config


def test_load_config():
    content = """
traders:
  - address: "0xabc123"
    label: "Test Trader"
  - username: "testuser"
    label: "By Username"
settings:
  fetch_interval_hours: 12
  lmdb_path: "./test_data"
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(content)
        f.flush()
        config = load_config(Path(f.name))

    assert len(config.traders) == 2
    assert config.traders[0].address == "0xabc123"
    assert config.traders[0].label == "Test Trader"
    assert config.traders[1].username == "testuser"
    assert config.settings.fetch_interval_hours == 12
    assert config.settings.lmdb_path == "./test_data"

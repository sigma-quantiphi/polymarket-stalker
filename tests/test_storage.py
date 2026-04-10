"""Tests for the storage module."""

import tempfile

import pandas as pd
import pytest

from stalker.config import Settings
from stalker.storage import Storage


@pytest.fixture
def storage(tmp_path):
    settings = Settings(lmdb_path=str(tmp_path / "testdb"), storage_backend="lmdb")
    return Storage(settings)


def test_save_and_load(storage):
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4.0, 5.0, 6.0]})
    storage.save("trades", "0xtest", df)
    loaded = storage.load("trades", "0xtest")
    assert len(loaded) == 3
    assert list(loaded.columns) == ["a", "b"]


def test_load_nonexistent(storage):
    result = storage.load("trades", "0xnonexistent")
    assert result.empty


def test_has_data(storage):
    assert not storage.has_data("trades", "0xtest")
    df = pd.DataFrame({"a": [1]})
    storage.save("trades", "0xtest", df)
    assert storage.has_data("trades", "0xtest")


def test_list_traders(storage):
    assert storage.list_traders("trades") == []
    df = pd.DataFrame({"a": [1]})
    storage.save("trades", "0xaddr1", df)
    storage.save("trades", "0xaddr2", df)
    traders = storage.list_traders("trades")
    assert sorted(traders) == ["0xaddr1", "0xaddr2"]


def test_save_empty_skips(storage):
    storage.save("trades", "0xtest", pd.DataFrame())
    assert not storage.has_data("trades", "0xtest")


def test_append(storage):
    df1 = pd.DataFrame({"a": [1, 2]})
    df2 = pd.DataFrame({"a": [3, 4]})
    storage.save("trades", "0xtest", df1)
    storage.append("trades", "0xtest", df2)
    loaded = storage.load("trades", "0xtest")
    assert len(loaded) == 4

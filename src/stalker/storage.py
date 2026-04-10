from __future__ import annotations

import logging

import arcticdb as adb
import pandas as pd

from stalker.config import Settings

logger = logging.getLogger(__name__)

LIBRARIES = ["trades", "activity", "positions", "closed_positions"]


class Storage:
    def __init__(self, settings: Settings):
        if settings.storage_backend == "s3":
            uri = (
                f"s3://s3.{settings.aws_region}.amazonaws.com"
                f":{settings.s3_bucket}?aws_auth=true"
            )
        else:
            uri = f"lmdb://{settings.lmdb_path}"

        logger.info("Connecting to ArcticDB: %s", uri)
        self.arctic = adb.Arctic(uri)

        for lib_name in LIBRARIES:
            if lib_name not in self.arctic.list_libraries():
                self.arctic.create_library(lib_name)

    def _lib(self, library: str) -> adb.library.Library:
        return self.arctic[library]

    def save(self, library: str, address: str, df: pd.DataFrame) -> None:
        if df.empty:
            logger.debug("Skipping empty DataFrame for %s/%s", library, address)
            return
        lib = self._lib(library)
        lib.write(address, df)
        logger.info("Saved %d rows to %s/%s", len(df), library, address)

    def load(self, library: str, address: str) -> pd.DataFrame:
        lib = self._lib(library)
        if address not in [s for s in lib.list_symbols()]:
            return pd.DataFrame()
        return lib.read(address).data

    def append(self, library: str, address: str, df: pd.DataFrame) -> None:
        if df.empty:
            return
        lib = self._lib(library)
        if address in [s for s in lib.list_symbols()]:
            lib.append(address, df)
            logger.info("Appended %d rows to %s/%s", len(df), library, address)
        else:
            lib.write(address, df)
            logger.info("Wrote %d rows to %s/%s (new)", len(df), library, address)

    def list_traders(self, library: str = "trades") -> list[str]:
        return list(self._lib(library).list_symbols())

    def has_data(self, library: str, address: str) -> bool:
        return address in self.list_traders(library)

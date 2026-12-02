"""Fetch one sparse, observed-only market into the private download batch."""

import logging
from pathlib import Path

from iaqf.data.downloader import DataDownloader

LOGGER = logging.getLogger(__name__)


def fetch_raw_market(downloader: DataDownloader, exchange: str, symbol: str) -> Path:
    """Fetch the market with the shared venue client and identify terminal CCXT errors."""
    from ccxt.base.errors import BaseError

    LOGGER.info("Downloading raw observations: %s %s", exchange, symbol)
    try:
        return downloader.fetch_raw_pair(symbol)
    except BaseError as error:
        raise RuntimeError(
            f"Raw download failed for {exchange} {symbol}: {error}"
        ) from error

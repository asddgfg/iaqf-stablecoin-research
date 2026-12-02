"""Retrieve historical one-minute candles through a reusable CCXT venue client."""

from pathlib import Path
from time import sleep

import pandas as pd

from iaqf.config import (
    DATA_DIR,
    END_DATE,
    LIMIT,
    MINUTE_MS,
    START_DATE,
    TIMEFRAME,
    market_filename,
)
from iaqf.data.candles import regularize_candles, validated_candles
from iaqf.utils.csv_io import atomic_write_csv
from iaqf.utils.time import minute_bounds


class DataDownloader:
    """Fetch and atomically publish complete historical snapshots for one venue."""

    def __init__(
        self,
        exchange_name: str,
        data_dir: str | Path = DATA_DIR,
        *,
        exchange=None,
        sleeper=sleep,
    ):
        """Reuse a rate-limited client, optionally substituting an offline test client."""
        if exchange is None:
            # Import on demand so local runs can use the cache without CCXT.
            import ccxt

            if exchange_name not in ccxt.exchanges:
                raise ValueError(f"Unknown CCXT exchange: {exchange_name}")
            exchange = getattr(ccxt, exchange_name)({"enableRateLimit": True})
        self.exchange = exchange
        self.exchange_name = exchange_name
        self.data_dir = Path(data_dir)
        self._sleep = sleeper

    def _request_page(
        self, symbol: str, since: int, limit: int, last: int, *, retry: bool
    ) -> list:
        """Retry the identical read-only page up to three times on transport failures."""
        kwargs = {
            "timeframe": TIMEFRAME,
            "since": since,
            "limit": limit,
            "params": {"until": last + MINUTE_MS - 1},
        }
        if not retry:
            return self.exchange.fetch_ohlcv(symbol, **kwargs)
        from ccxt.base.errors import InvalidNonce, NetworkError

        # Unsupported history, a bad symbol or a malformed candle need a data
        # or caller correction. Only a failed connection or temporary venue
        # rejection should reissue the identical window.
        for delay in (1, 2):
            try:
                return self.exchange.fetch_ohlcv(symbol, **kwargs)
            except (ConnectionError, TimeoutError, NetworkError) as error:
                # CCXT also derives nonce and checksum errors from NetworkError.
                # Repeating the same request will not repair these data errors.
                if isinstance(error, InvalidNonce):
                    raise
                self._sleep(delay)
        return self.exchange.fetch_ohlcv(symbol, **kwargs)

    def _fetch_window(
        self, symbol: str, start: int, end: int, *, retry: bool = False
    ) -> list:
        """Request consecutive bounded pages, retaining rows in each requested window."""
        rows = []
        # Advance by the requested time span even when a venue returns no ticks.
        # A thin order book may resume trading after one or more empty pages.
        for since in range(start, end + MINUTE_MS, LIMIT * MINUTE_MS):
            last = min(since + (LIMIT - 1) * MINUTE_MS, end)
            limit = (last - since) // MINUTE_MS + 1
            page = self._request_page(symbol, since, limit, last, retry=retry)
            window_rows = [row for row in page if since <= row[0] <= last]
            if page and not window_rows:
                raise ValueError(
                    f"{self.exchange_name} {symbol} returned candles outside "
                    f"the requested window beginning at {since} ms"
                )
            rows.extend(window_rows)
        return rows

    def fetch_pair(
        self, symbol: str, start_date: str = START_DATE, end_date: str = END_DATE
    ) -> Path:
        """Compatibility API for callers that request a regularized market CSV.

        Exchange, pagination and validation errors propagate before the
        destination is replaced. The acquisition workflow uses fetch_raw_pair
        instead, which preserves the exchange's sparse coverage.
        """
        start, end = minute_bounds(start_date, end_date)
        destination = self.data_dir / market_filename(self.exchange_name, symbol)
        rows = self._fetch_window(symbol, start, end)
        frame = regularize_candles(rows, start, end)
        return atomic_write_csv(frame, destination)

    def fetch_raw_pair(
        self, symbol: str, start_date: str = START_DATE, end_date: str = END_DATE
    ) -> Path:
        """Save only exchange-supplied observations for the inclusive time window.

        Pagination can return the same candle twice. Collapse identical copies
        and reject conflicting records before writing. Genuine zero-volume candles
        remain observations; absent minutes are represented only during cleaning.
        """
        start, end = minute_bounds(start_date, end_date)
        candles = validated_candles(self._fetch_window(symbol, start, end, retry=True))
        observations = candles.sort_index().reset_index()
        dates = pd.to_datetime(observations["timestamp"], unit="ms", utc=True)
        observations.insert(0, "datetime", dates)
        observations["is_observed"] = True
        return atomic_write_csv(
            observations, self.data_dir / market_filename(self.exchange_name, symbol)
        )

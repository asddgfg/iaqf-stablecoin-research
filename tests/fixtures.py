"""Shared minute-candle inputs for offline workflow tests."""

import csv
from pathlib import Path

MARKETS = (
    "binanceus_BTC_USDC.csv",
    "binanceus_BTC_USDT.csv",
    "bitstamp_BTC_USD.csv",
    "bitstamp_BTC_USDC.csv",
    "coinbase_BTC_USD.csv",
    "coinbase_BTC_USDC.csv",
)


def write_snapshots(directory: Path) -> None:
    """Write three UTC minutes in the timestamp formats used by historical exports."""
    directory.mkdir(parents=True)
    timestamps = (
        "2023-03-01T00:00:00Z",
        "2023-02-28 19:01:00-05:00",
        "2023-03-01T00:02:00.000+00:00",
    )
    for filename in MARKETS:
        is_usdc = filename == "bitstamp_BTC_USDC.csv"
        price = 101 if is_usdc else 100
        with (directory / filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                ("datetime", "timestamp", "open", "high", "low", "close", "volume")
            )
            for minute, stamp in enumerate(timestamps):
                # Only the Bitstamp USDC book has an inactive last minute. The
                # BTC close still exists, but it cannot establish a matched trade.
                volume = int(not (is_usdc and minute == 2))
                epoch_ms = 1_677_628_800_000 + minute * 60_000
                writer.writerow((stamp, epoch_ms, price, price, price, price, volume))

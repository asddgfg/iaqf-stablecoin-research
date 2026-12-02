"""Convert raw markets into UTC-indexed prices eligible for comparisons."""

from pathlib import Path

import numpy as np
import pandas as pd

from iaqf.config import DATA_DIR
from iaqf.data.candles import valid_ohlc
from iaqf.utils.observations import observation_flags


def utc_minute_keys(values: pd.Series, source: str) -> pd.Series:
    """Parse UTC timestamps and reject missing, duplicated or subminute keys."""
    times = pd.to_datetime(values, utc=True, errors="raise", format="mixed")
    if times.isna().any() or times.duplicated().any():
        raise ValueError(f"{source}: missing or duplicate UTC timestamp")
    if not times.eq(times.dt.floor("min")).all():
        raise ValueError(f"{source}: timestamp outside the one-minute grid")
    return times


def traded_minutes(close: pd.Series, volume: pd.Series) -> pd.Series:
    """Select positive finite closes backed by positive finite minute volume."""
    return np.isfinite(volume) & volume.gt(0) & np.isfinite(close) & close.gt(0)


def _observed_minutes(flags: pd.Series, volume: pd.Series, path: Path) -> pd.Series:
    """Validate provenance labels before selecting candles supplied by a venue."""
    normalized = observation_flags(flags)
    if not normalized.isin(["true", "false"]).all():
        raise ValueError(f"{path}: invalid is_observed flag")
    if (normalized.eq("false") & volume.ne(0)).any():
        raise ValueError(f"{path}: synthetic candle without zero volume")
    return normalized.eq("true")


def _trade_range(candles: pd.DataFrame, traded: pd.Series) -> pd.Series:
    """Measure (high − low) / open for valid OHLC bars with a recorded trade."""
    ohlc = candles[["open", "high", "low", "close"]].apply(pd.to_numeric)
    # An intraminute OHLC range measures price dispersion, not a bid-ask spread.
    return (ohlc["high"] - ohlc["low"]) / ohlc["open"].where(traded & valid_ohlc(ohlc))


def clean_candle_frame(
    candles: pd.DataFrame, col_name: str, path: Path, *, include_range: bool = False
) -> pd.DataFrame:
    """Normalize timestamps and mask untraded closes and ranges, preserving volume."""
    required = {"datetime", "close", "volume"}
    if include_range:
        required.update(("open", "high", "low"))
    if candles.empty or not required.issubset(candles):
        raise ValueError(
            f"{path}: expected nonempty candle data with {sorted(required)}"
        )
    times = utc_minute_keys(candles["datetime"], str(path))
    close = pd.to_numeric(candles["close"], errors="raise")
    volume = pd.to_numeric(candles["volume"], errors="raise")
    eligible = traded_minutes(close, volume)
    # Archived observations have no provenance flag. A carried close with zero
    # volume is ineligible in both old and new snapshots.
    if "is_observed" in candles:
        eligible &= _observed_minutes(candles["is_observed"], volume, path)
    frame = pd.DataFrame(
        {
            "datetime": times,
            col_name: close.where(eligible),
            f"{col_name}_volume": volume,
        }
    )
    if include_range:
        frame[f"{col_name}_range"] = _trade_range(candles, eligible)
    return frame.sort_values("datetime", ignore_index=True)


def load_pair(
    filename: str | Path,
    col_name: str,
    data_dir: str | Path = DATA_DIR,
    *,
    include_range: bool = False,
) -> pd.DataFrame:
    """Read the given market and return eligible observations on its recorded minutes."""
    path = Path(data_dir) / filename
    return clean_candle_frame(
        pd.read_csv(path), col_name, path, include_range=include_range
    )

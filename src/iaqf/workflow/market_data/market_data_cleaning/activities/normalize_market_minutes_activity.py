"""Normalize audited raw candles for one cleaned market checkpoint."""

from pathlib import Path

import pandas as pd

from iaqf.data.cleaning import clean_candle_frame


def normalize_market_minutes(
    market: str, candles: pd.DataFrame, raw_file: Path
) -> pd.DataFrame:
    """Build the eligible market series over its supplied minute span."""
    observations = clean_candle_frame(
        candles, market, raw_file, include_range=market in {"bs_usdc", "cb_usdc"}
    ).set_index("datetime")
    # Expand only the recorded span. Missing minutes have unknown prices and
    # volumes; a genuine zero-volume candle still retains its reported zero.
    grid = pd.date_range(observations.index[0], observations.index[-1], freq="min")
    return observations.reindex(grid).rename_axis("datetime").reset_index()

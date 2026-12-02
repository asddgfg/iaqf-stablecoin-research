"""Read persisted minute-level results for the independent reporting workflows."""

from pathlib import Path

import pandas as pd

from iaqf.data.cleaning import utc_minute_keys

from .comparisons import COINBASE_USDC_USD, REPORT_COMPARISONS
from .regimes import RETURN_MARKETS


def read_analyzed_minutes(path: Path) -> pd.DataFrame:
    """Restore UTC times, nullable fee flags and exact floating-point prices.

    Missing fee flags indicate an ineligible pair. Keeping them distinct from a
    false flag makes a restarted report use exactly the original observations.
    """
    flags = {
        f"exceeds_cost_{pair.name}": "boolean"
        for pair in REPORT_COMPARISONS
        if pair.fee is not None
    }
    minutes = pd.read_csv(path, dtype=flags, float_precision="round_trip")
    required = {
        "datetime",
        "regime",
        "cb_usdc_range",
        "bs_usdc_range",
        COINBASE_USDC_USD.difference_column,
        *flags,
        *(f"pct_basis_{pair.name}" for pair in REPORT_COMPARISONS),
        *(f"abs_log_return_{market}" for market in RETURN_MARKETS),
    }
    missing = sorted(required.difference(minutes.columns))
    if missing:
        raise ValueError(f"{path}: missing analysis columns: {', '.join(missing)}")
    if minutes.empty:
        raise ValueError(f"{path}: the analysis checkpoint contains no minutes")
    minutes["datetime"] = utc_minute_keys(minutes["datetime"], str(path))
    return minutes

"""Construct the common UTC minute index and the configured price differences."""

import pandas as pd

from iaqf.analysis.dataset import assemble_q1_dataset


def align_market_minutes(markets: list[pd.DataFrame]) -> pd.DataFrame:
    """Join eligible observed prices and volumes from each market into one panel."""
    return assemble_q1_dataset(markets)

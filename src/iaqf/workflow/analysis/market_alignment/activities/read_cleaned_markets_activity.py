"""Take a consistent read of all six cleaned market checkpoints."""

from pathlib import Path

import pandas as pd

from iaqf.analysis.dataset import read_cleaned_market
from iaqf.config import MARKETS
from iaqf.workflow.publication import publication_lock


def read_cleaned_markets(cleaned_dir: Path) -> list[pd.DataFrame]:
    """Read the markets in schema order while the cleaning publisher's lock is held."""
    # A refresh can replace the entire batch. Hold the lock until each CSV has
    # been materialized, then release it before doing the join or publishing.
    with publication_lock(cleaned_dir.parent):
        return [
            read_cleaned_market(cleaned_dir / filename, market)
            for market, filename in MARKETS.items()
        ]

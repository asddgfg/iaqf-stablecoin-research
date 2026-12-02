"""Calculate each comparison from a validated alignment checkpoint."""

from pathlib import Path

import pandas as pd

from iaqf.analysis import analyze_bases, read_prepared_dataset


def calculate_minute_bases(dataset_path: Path) -> pd.DataFrame:
    """Return per-minute bases, fee breaches, UTC regimes and absolute returns."""
    return analyze_bases(read_prepared_dataset(dataset_path))

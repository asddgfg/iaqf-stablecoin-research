"""Publish the compact period-by-comparison research table."""

from pathlib import Path

import pandas as pd

from iaqf.utils.csv_io import atomic_write_csv


def write_period_summary(summary: pd.DataFrame, output_dir: Path) -> Path:
    """Write the period summary in its canonical column order and location."""
    return atomic_write_csv(summary, output_dir / "tables/q1_summary.csv")

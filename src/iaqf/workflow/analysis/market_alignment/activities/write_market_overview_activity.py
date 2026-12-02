"""Produce the compact market-price view used by the historical study."""

from pathlib import Path

import pandas as pd

from iaqf.analysis.dataset import overview_from_dataset
from iaqf.utils.csv_io import atomic_write_csv


def write_market_overview(panel: pd.DataFrame, output_dir: Path) -> Path:
    """Save the overview derived from the same aligned panel as the detail table."""
    return atomic_write_csv(
        overview_from_dataset(panel), output_dir / "tables/basis_output.csv"
    )

"""Persist the aligned input for the basis analysis workflow."""

from pathlib import Path

import pandas as pd

from iaqf.utils.csv_io import atomic_write_csv


def write_aligned_dataset(panel: pd.DataFrame, output_dir: Path) -> Path:
    """Save all aligned market columns using the published CSV schema."""
    return atomic_write_csv(panel, output_dir / "tables/q1_basis_dataset.csv")

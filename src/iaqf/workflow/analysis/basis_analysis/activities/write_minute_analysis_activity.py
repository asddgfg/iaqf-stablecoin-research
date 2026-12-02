"""Save the detailed result table consumed by downstream reporting."""

from pathlib import Path

import pandas as pd

from iaqf.utils.csv_io import atomic_write_csv


def write_minute_analysis(minutes: pd.DataFrame, output_dir: Path) -> Path:
    """Atomically write all analyzed minutes and retain missing observations."""
    return atomic_write_csv(minutes, output_dir / "tables/q1_analysis_output.csv")

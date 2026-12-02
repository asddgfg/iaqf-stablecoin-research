"""Load the analysis checkpoint once for the complete rendering batch."""

from pathlib import Path

import pandas as pd

from iaqf.analysis.artifacts import read_analyzed_minutes


def load_figure_minutes(path: Path) -> pd.DataFrame:
    """Restore UTC timestamps and nulls so gaps and fee rates plot correctly."""
    return read_analyzed_minutes(path)

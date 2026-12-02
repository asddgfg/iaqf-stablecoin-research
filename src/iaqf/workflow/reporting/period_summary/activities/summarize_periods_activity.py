"""Measure coverage, basis extrema and fee-band breaches by event period."""

from pathlib import Path

import pandas as pd

from iaqf.analysis.artifacts import read_analyzed_minutes
from iaqf.analysis.summary import summarize_bases


def summarize_periods(analysis_path: Path) -> pd.DataFrame:
    """Summarize eligible comparisons using the precision of the saved checkpoint."""
    return summarize_bases(read_analyzed_minutes(analysis_path))

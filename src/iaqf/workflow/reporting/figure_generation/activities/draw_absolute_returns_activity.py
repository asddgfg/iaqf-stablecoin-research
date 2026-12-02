"""Compare mean absolute one-minute BTC returns by market and regime."""

from pathlib import Path

import pandas as pd

from iaqf.reporting.charts import plot_absolute_returns
from iaqf.reporting.figures import prepare_figure_path


def draw_absolute_returns(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 7 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 7)
    plot_absolute_returns(minutes, destination)
    return destination

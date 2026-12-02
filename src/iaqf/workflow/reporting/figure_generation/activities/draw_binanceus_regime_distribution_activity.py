"""Draw the Binance.US stablecoin basis distribution in each UTC regime."""

from pathlib import Path

import pandas as pd

from iaqf.reporting.charts import plot_basis_distribution
from iaqf.reporting.figures import prepare_figure_path


def draw_binanceus_regime_distribution(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 5 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 5)
    plot_basis_distribution(minutes, destination)
    return destination

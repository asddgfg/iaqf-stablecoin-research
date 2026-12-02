"""Compare BTC/USDC trading ranges on each venue's eligible minute candles."""

from pathlib import Path

import pandas as pd

from iaqf.reporting.charts import plot_time_series
from iaqf.reporting.figures import prepare_figure_path


def draw_usdc_intraminute_ranges(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 8 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 8)
    plot_time_series(
        minutes,
        destination,
        "BTC/USDC traded price range within each minute",
        [
            ("cb_usdc_range", "Coinbase", "#2459a0"),
            ("bs_usdc_range", "Bitstamp", "#b74913"),
        ],
        "(High − low) / open",
    )
    return destination

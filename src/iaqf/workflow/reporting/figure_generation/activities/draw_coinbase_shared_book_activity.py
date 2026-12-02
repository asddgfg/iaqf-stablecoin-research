"""Draw the absolute difference between Coinbase's two reported closes."""

from pathlib import Path

import pandas as pd

from iaqf.reporting.charts import plot_time_series
from iaqf.reporting.figures import prepare_figure_path


def draw_coinbase_shared_book(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 4 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 4)
    plot_time_series(
        minutes,
        destination,
        "Coinbase BTC/USDC and BTC/USD reported closes",
        [("basis_cb_usdc_minus_cb_usd", "BTC/USDC minus BTC/USD", "#2459a0")],
        "Quote units per BTC",
        percentage=False,
    )
    return destination

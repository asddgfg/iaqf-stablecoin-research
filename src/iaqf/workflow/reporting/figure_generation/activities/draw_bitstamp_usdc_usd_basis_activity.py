"""Plot Bitstamp's same-venue USDC basis with its fee band."""

from pathlib import Path

import pandas as pd

from iaqf.config import ROUND_TRIP_USDC_USD_BITSTAMP
from iaqf.reporting.charts import plot_time_series
from iaqf.reporting.figures import prepare_figure_path


def draw_bitstamp_usdc_usd_basis(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 3 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 3)
    plot_time_series(
        minutes,
        destination,
        "Bitstamp BTC/USDC vs BTC/USD",
        [("pct_basis_usdc_usd_bitstamp", "BTC/USDC vs BTC/USD", "#b74913")],
        "BTC quote basis",
        fee=ROUND_TRIP_USDC_USD_BITSTAMP,
    )
    return destination

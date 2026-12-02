"""Plot the cross-venue USDT basis and its assumed two-leg fee band."""

from pathlib import Path

import pandas as pd

from iaqf.config import ROUND_TRIP_USDT_USD
from iaqf.reporting.charts import plot_time_series
from iaqf.reporting.figures import prepare_figure_path


def draw_usdt_usd_fee_band(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 1 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 1)
    plot_time_series(
        minutes,
        destination,
        "BTC/USDT on Binance.US vs BTC/USD on Coinbase",
        [("pct_basis_usdt_usd", "BTC/USDT vs BTC/USD", "#2459a0")],
        "BTC quote basis",
        fee=ROUND_TRIP_USDT_USD,
    )
    return destination

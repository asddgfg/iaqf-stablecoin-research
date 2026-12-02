"""Compare the two stablecoin BTC quotes against the same dollar reference."""

from pathlib import Path

import pandas as pd

from iaqf.reporting.charts import plot_time_series
from iaqf.reporting.figures import prepare_figure_path


def draw_driver_comparison(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 2 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 2)
    plot_time_series(
        minutes,
        destination,
        "USDT- and USDC-quoted BTC vs Coinbase BTC/USD",
        [
            ("pct_basis_usdt_usd", "Binance.US BTC/USDT", "#2459a0"),
            ("pct_basis_usdc_usd", "Bitstamp BTC/USDC", "#b74913"),
        ],
        "BTC quote basis",
    )
    return destination

"""Compare Coinbase and Bitstamp using each venue's own BTC/USD reference."""

from pathlib import Path

import pandas as pd

from iaqf.reporting.charts import plot_time_series
from iaqf.reporting.figures import prepare_figure_path


def draw_usdc_venue_comparison(minutes: pd.DataFrame, figure_dir: Path) -> Path:
    """Render Figure 6 and return its canonical JPEG path."""
    destination = prepare_figure_path(figure_dir, 6)
    plot_time_series(
        minutes,
        destination,
        "BTC/USDC relative to BTC/USD on the same venue",
        [
            ("pct_basis_usdc_usd_coinbase", "Coinbase", "#2459a0"),
            ("pct_basis_usdc_usd_bitstamp", "Bitstamp", "#b74913"),
        ],
        "BTC quote basis",
    )
    return destination

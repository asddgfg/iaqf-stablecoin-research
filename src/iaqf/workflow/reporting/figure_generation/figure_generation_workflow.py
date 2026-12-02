"""Orchestrate one private activity for each of the eight report figures."""

from pathlib import Path

import pandas as pd

from iaqf.workflow.publication import staged_results

from .activities.draw_absolute_returns_activity import draw_absolute_returns
from .activities.draw_binanceus_regime_distribution_activity import (
    draw_binanceus_regime_distribution,
)
from .activities.draw_bitstamp_usdc_usd_basis_activity import (
    draw_bitstamp_usdc_usd_basis,
)
from .activities.draw_coinbase_shared_book_activity import draw_coinbase_shared_book
from .activities.draw_driver_comparison_activity import draw_driver_comparison
from .activities.draw_usdc_intraminute_ranges_activity import (
    draw_usdc_intraminute_ranges,
)
from .activities.draw_usdc_venue_comparison_activity import draw_usdc_venue_comparison
from .activities.draw_usdt_usd_fee_band_activity import draw_usdt_usd_fee_band
from .activities.load_figure_minutes_activity import load_figure_minutes


class FigureGenerationWorkflow:
    """Render the complete figure set from one in-memory analysis generation."""

    def draw_into(self, minutes: pd.DataFrame, figure_dir: Path) -> None:
        """Draw the eight numbered charts into a caller-provided figure directory."""
        draw_usdt_usd_fee_band(minutes, figure_dir)
        draw_driver_comparison(minutes, figure_dir)
        draw_bitstamp_usdc_usd_basis(minutes, figure_dir)
        draw_coinbase_shared_book(minutes, figure_dir)
        draw_binanceus_regime_distribution(minutes, figure_dir)
        draw_usdc_venue_comparison(minutes, figure_dir)
        draw_absolute_returns(minutes, figure_dir)
        draw_usdc_intraminute_ranges(minutes, figure_dir)

    def run(self, analysis_path: Path, output_dir: Path) -> Path:
        """Publish the figure directory only after every JPEG is rendered."""
        minutes = load_figure_minutes(analysis_path)
        with staged_results(output_dir) as staged:
            self.draw_into(minutes, staged / "figures")
        return output_dir / "figures"

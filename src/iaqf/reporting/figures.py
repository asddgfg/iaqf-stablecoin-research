"""Published figure filenames and the original in-memory chart entry point."""

from pathlib import Path

import pandas as pd

# Index order follows the paper. Workflows and callers use these names when
# verifying or presenting a complete generation of research charts.
FIGURE_FILENAMES = (
    "q1_plot1_usdt_vs_usd_cost_band.jpg",
    "q1_plot2_driver_comparison.jpg",
    "q1_plot3_bitstamp_usdc_usd.jpg",
    "q1_plot4_coinbase_shared_book.jpg",
    "q1_plot5_binanceus_regimes.jpg",
    "q1_plot6_usdc_venue_comparison.jpg",
    "q1_plot7_absolute_returns.jpg",
    "q1_plot8_usdc_intraminute_range.jpg",
)


def prepare_figure_path(directory: Path, number: int) -> Path:
    """Create the destination directory and resolve a one-based report figure number."""
    if not 1 <= number <= len(FIGURE_FILENAMES):
        raise ValueError(f"Unknown report figure number: {number}")
    directory.mkdir(parents=True, exist_ok=True)
    return directory / FIGURE_FILENAMES[number - 1]


def make_plots_q1(results: pd.DataFrame, figure_dir: str | Path) -> None:
    """Draw the eight canonical JPEGs directly from an existing analysis dataframe."""
    from iaqf.workflow.reporting.figure_generation import FigureGenerationWorkflow

    FigureGenerationWorkflow().draw_into(results, Path(figure_dir))

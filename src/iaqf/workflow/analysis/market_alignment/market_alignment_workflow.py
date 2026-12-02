"""Orchestrate the aligned dataset and its market-price overview."""

from pathlib import Path

from iaqf.workflow.publication import staged_results

from .activities.align_market_minutes_activity import align_market_minutes
from .activities.read_cleaned_markets_activity import read_cleaned_markets
from .activities.write_aligned_dataset_activity import write_aligned_dataset
from .activities.write_market_overview_activity import write_market_overview


class MarketAlignmentWorkflow:
    """Publish the overview and detailed dataset from one cleaned market generation."""

    def run(self, cleaned_dir: Path, output_dir: Path) -> Path:
        """Return the aligned dataset path after both related products commit."""
        markets = read_cleaned_markets(cleaned_dir)
        panel = align_market_minutes(markets)
        with staged_results(output_dir) as staged:
            write_market_overview(panel, staged)
            dataset = write_aligned_dataset(panel, staged)
        return output_dir / dataset.relative_to(staged)

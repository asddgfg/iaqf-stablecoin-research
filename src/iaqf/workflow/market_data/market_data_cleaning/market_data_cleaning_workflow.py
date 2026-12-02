"""Run minute normalization and checkpoint persistence for one audited market."""

from pathlib import Path

import pandas as pd

from .activities.normalize_market_minutes_activity import normalize_market_minutes
from .activities.write_market_checkpoint_activity import write_market_checkpoint


class MarketDataCleaningWorkflow:
    """Child workflow for the audited candles of one market."""

    def run(
        self, market: str, candles: pd.DataFrame, raw_file: Path, cleaned_dir: Path
    ) -> Path:
        """Transform the observations and persist an independent cleaned checkpoint."""
        raw_file, cleaned_dir = Path(raw_file), Path(cleaned_dir)
        minutes = normalize_market_minutes(market, candles, raw_file)
        return write_market_checkpoint(market, minutes, raw_file, cleaned_dir)

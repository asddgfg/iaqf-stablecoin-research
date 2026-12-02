"""Run the raw-fetch and verification activities for one exchange."""

from pathlib import Path

from iaqf.data.downloader import DataDownloader
from iaqf.data.validation import DataValidator

from .activities.fetch_raw_market_activity import fetch_raw_market
from .activities.validate_downloaded_market_activity import validate_downloaded_market


class ExchangeDownloadWorkflow:
    """Child workflow for a venue's acquisition work within a private batch."""

    def run(self, exchange: str, symbols: tuple[str, ...], staging_dir: Path) -> None:
        """Fetch and verify each market before issuing the next request to this venue."""
        downloader = DataDownloader(exchange, data_dir=staging_dir)
        validator = DataValidator(data_dir=staging_dir)
        for symbol in symbols:
            snapshot = fetch_raw_market(downloader, exchange, symbol)
            validate_downloaded_market(validator, snapshot)

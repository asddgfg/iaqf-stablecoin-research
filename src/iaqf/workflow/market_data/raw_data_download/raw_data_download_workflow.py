"""Coordinate venue downloads and publish a complete set of raw market snapshots."""

from pathlib import Path

from iaqf.workflow.publication import staged_results

from ..exchange_download import ExchangeDownloadWorkflow
from .activities.plan_market_downloads_activity import plan_market_downloads


class RawDataDownloadWorkflow:
    """Verify an offline cache, complete a partial one, or refresh a live-data copy."""

    def run(
        self, data_dir: Path, *, offline: bool = False, refresh: bool = False
    ) -> tuple[Path, ...]:
        """Return all six raw paths only after every requested venue succeeds."""
        data_dir = Path(data_dir)
        plan = plan_market_downloads(data_dir, offline=offline, refresh=refresh)
        if plan.requested:
            # Missing-only runs recheck the cache under the publication lock.
            # A failed refresh never exposes a mix of old and new venues.
            with staged_results(data_dir, preserve_existing=not refresh) as staging:
                for venue, symbols in plan.requested.items():
                    ExchangeDownloadWorkflow().run(venue, symbols, staging)
        return plan.files

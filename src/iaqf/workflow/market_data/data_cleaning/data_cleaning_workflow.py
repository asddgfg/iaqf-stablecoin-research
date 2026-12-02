"""Coordinate the quality-audit and single-market cleaning child workflows."""

from pathlib import Path

from iaqf.config import MARKETS
from iaqf.workflow.publication import staged_results

from ..data_quality_audit import DataQualityAuditWorkflow
from ..market_data_cleaning import MarketDataCleaningWorkflow
from ..paths import AUDIT_FILE, require_separate_outputs
from .activities.finalize_cleaned_batch_activity import finalize_cleaned_batch


class DataCleaningWorkflow:
    """Own the six-market cleaning batch and its raw-data quality audit."""

    def run(
        self, data_dir: Path, output_dir: Path, *, diagnostic_path: Path | None = None
    ) -> Path:
        """Publish checked market series and their source audit as one generation."""
        data_dir, output_dir = Path(data_dir), Path(output_dir)
        cleaned = output_dir / "cleaned"
        audit_path = output_dir / AUDIT_FILE
        diagnostic = (
            Path(diagnostic_path) if diagnostic_path is not None else audit_path
        )
        require_separate_outputs(data_dir, cleaned, audit_path, diagnostic)
        batch = DataQualityAuditWorkflow().inspect_snapshot(data_dir, diagnostic)
        with staged_results(output_dir) as staging:
            # Each child sees the same frames that were audited under the raw lock.
            for market, candles in batch.frames.items():
                MarketDataCleaningWorkflow().run(
                    market, candles, data_dir / MARKETS[market], staging / "cleaned"
                )
            finalize_cleaned_batch(staging, batch.audit)
        return cleaned

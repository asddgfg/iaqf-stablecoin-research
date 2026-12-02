"""Coordinate quality checks on one consistent generation of raw study inputs."""

from pathlib import Path

from iaqf.config import MARKETS
from iaqf.data.validation import DataValidator
from iaqf.workflow.publication import publication_lock, staged_results

from ..paths import AUDIT_FILE, require_separate_outputs
from .activities.assemble_quality_audit_activity import assemble_quality_audit
from .activities.read_market_audit_activity import read_market_audit
from .activities.write_quality_audit_activity import write_quality_audit
from .models import AuditedMarkets


class DataQualityAuditWorkflow:
    """Report structural defects separately from low volume or thin coverage."""

    def inspect_snapshot(self, data_dir: Path, diagnostic_path: Path) -> AuditedMarkets:
        """Read a consistent generation and publish a diagnostic if any market fails."""
        data_dir, diagnostic_path = Path(data_dir), Path(diagnostic_path)
        require_separate_outputs(data_dir, diagnostic_path)
        validator = DataValidator(data_dir=data_dir)
        # Pin all six reads before a concurrent download can replace any market.
        with publication_lock(data_dir):
            markets = {
                market: read_market_audit(validator, data_dir / name)
                for market, name in MARKETS.items()
            }
        snapshot = assemble_quality_audit(markets)
        if snapshot.failed_files:
            write_quality_audit(snapshot.audit, diagnostic_path, data_dir)
            names = ", ".join(snapshot.failed_files)
            raise ValueError(f"Invalid market data in {names}. See {diagnostic_path}")
        return snapshot

    def run(
        self, data_dir: Path, output_dir: Path, *, diagnostic_path: Path | None = None
    ) -> Path:
        """Publish only the quality audit, without materializing any cleaned markets."""
        data_dir, output_dir = Path(data_dir), Path(output_dir)
        audit_path = output_dir / AUDIT_FILE
        diagnostic = (
            Path(diagnostic_path) if diagnostic_path is not None else audit_path
        )
        require_separate_outputs(data_dir, audit_path, diagnostic)
        snapshot = self.inspect_snapshot(data_dir, diagnostic)
        with staged_results(output_dir) as staging:
            write_quality_audit(snapshot.audit, staging / AUDIT_FILE, data_dir)
        return audit_path

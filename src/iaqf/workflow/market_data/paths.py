"""Paths and source-evidence protection shared by the market-data workflows."""

from pathlib import Path

AUDIT_FILE = Path("tables") / "missing_report.csv"


def require_separate_outputs(data_dir: Path, *targets: Path) -> None:
    """Reject real or symlinked output paths that would alter the raw evidence."""
    raw = data_dir.resolve()
    if any(path.resolve().is_relative_to(raw) for path in targets):
        raise ValueError(
            "Outputs and diagnostics must be outside the raw data directory"
        )

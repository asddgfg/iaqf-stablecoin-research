"""Verify the schema and provenance of a newly downloaded market artifact."""

from pathlib import Path

from iaqf.data.validation import STRUCTURAL_ERRORS, DataValidator


def validate_downloaded_market(validator: DataValidator, snapshot: Path) -> None:
    """Require real exchange observations and reject structural defects before publication."""
    audit = validator.check_file(snapshot)
    # Legacy archives may lack observation labels. New downloads carry a true
    # label on every raw row and must never contain synthetic minute fills.
    if (
        not audit["actual"]
        or audit["observed_rows"] != audit["actual"]
        or any(audit[column] for column in STRUCTURAL_ERRORS)
    ):
        raise ValueError(f"Invalid downloaded market data in {snapshot.name}")

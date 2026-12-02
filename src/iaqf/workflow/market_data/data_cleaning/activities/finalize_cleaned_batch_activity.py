"""Verify the six cleaned artifacts before attaching their source-quality report."""

from pathlib import Path

import pandas as pd

from iaqf.config import MARKETS
from iaqf.utils.csv_io import atomic_write_csv

from ...paths import AUDIT_FILE


def finalize_cleaned_batch(staging_dir: Path, audit: pd.DataFrame) -> Path:
    """Record the audit only after every required market checkpoint has materialized."""
    cleaned_dir = staging_dir / "cleaned"
    missing = [name for name in MARKETS.values() if not (cleaned_dir / name).is_file()]
    if missing:
        raise ValueError(f"Incomplete cleaned market batch: {', '.join(missing)}")
    return atomic_write_csv(audit, staging_dir / AUDIT_FILE)

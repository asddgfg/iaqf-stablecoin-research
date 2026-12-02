"""Persist the sorted raw market audit or its failure diagnostic."""

from pathlib import Path

import pandas as pd

from iaqf.utils.csv_io import atomic_write_csv

from ...paths import require_separate_outputs


def write_quality_audit(audit: pd.DataFrame, destination: Path, raw_dir: Path) -> Path:
    """Atomically write the audit outside the source-evidence directory."""
    require_separate_outputs(raw_dir, destination)
    return atomic_write_csv(audit, destination)

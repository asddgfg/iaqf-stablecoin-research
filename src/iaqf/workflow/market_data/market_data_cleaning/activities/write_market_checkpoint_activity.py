"""Write the normalized price and volume series for one market."""

from pathlib import Path

import pandas as pd

from iaqf.config import MARKETS
from iaqf.utils.csv_io import atomic_write_csv

from ...paths import require_separate_outputs


def write_market_checkpoint(
    market: str, minutes: pd.DataFrame, raw_file: Path, cleaned_dir: Path
) -> Path:
    """Atomically publish the canonical market CSV while protecting its raw evidence."""
    target = cleaned_dir / MARKETS[market]
    require_separate_outputs(raw_file.resolve().parent, target)
    return atomic_write_csv(minutes, target)

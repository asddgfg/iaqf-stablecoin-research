"""Values passed between the quality-audit activities and the cleaning workflow."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class MarketAudit:
    """One market's checked source data and its quality table row."""

    candles: pd.DataFrame | None
    counts: dict[str, str | int]


@dataclass(frozen=True)
class AuditedMarkets:
    """The six source frames, quality table and rejected files from one generation."""

    frames: dict[str, pd.DataFrame]
    audit: pd.DataFrame
    failed_files: tuple[str, ...] = ()

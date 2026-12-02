"""Assemble per-market reads into the reproducible batch quality table."""

import pandas as pd

from iaqf.data.validation import STRUCTURAL_ERRORS

from ..models import AuditedMarkets, MarketAudit


def assemble_quality_audit(markets: dict[str, MarketAudit]) -> AuditedMarkets:
    """Retain the source frames and separate structural defects from sparse trading."""
    frames = {}
    rows = []
    failed = []
    for market, item in markets.items():
        if item.candles is not None:
            frames[market] = item.candles
        counts = item.counts
        if "error" in counts or any(counts[column] for column in STRUCTURAL_ERRORS):
            failed.append(str(counts["file"]))
        rows.append(counts)
    table = pd.DataFrame(rows).sort_values("file", ignore_index=True)
    return AuditedMarkets(frames, table, tuple(failed))

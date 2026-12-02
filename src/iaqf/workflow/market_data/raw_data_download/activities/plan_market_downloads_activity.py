"""Inventory cached raw markets and plan acquisition for the selected mode."""

from pathlib import Path

from iaqf.config import DATA_DIR, MARKETS, PAIRS, market_filename

from ..models import DownloadPlan


def plan_market_downloads(
    data_dir: Path, *, offline: bool, refresh: bool
) -> DownloadPlan:
    """Return requested pairs per venue, or list every file missing for offline use."""
    if refresh and offline:
        raise ValueError("An offline download cannot refresh live market data")
    if refresh and data_dir.resolve() == DATA_DIR.resolve():
        raise ValueError(
            "Refresh requires a separate data directory for live downloads"
        )

    files = tuple(data_dir / name for name in MARKETS.values())
    # Inventory once so the error message and venue requests reflect the same check.
    missing = {path.name for path in files if not path.is_file()}
    if missing and offline:
        names = ", ".join(path.name for path in files if path.name in missing)
        raise FileNotFoundError(f"Missing market files in {data_dir}: {names}")

    requested = {}
    for venue, symbols in PAIRS.items():
        needed = tuple(
            s for s in symbols if refresh or market_filename(venue, s) in missing
        )
        if needed:
            requested[venue] = needed
    return DownloadPlan(files, requested)

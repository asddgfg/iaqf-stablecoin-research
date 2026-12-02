"""Read and audit one raw market without losing the batch's other diagnostics."""

from pathlib import Path

from iaqf.data.validation import DataValidator

from ..models import MarketAudit


def read_market_audit(validator: DataValidator, path: Path) -> MarketAudit:
    """Return the exact source frame and audit row, including a missing/schema error."""
    try:
        frame, counts = validator.read_audited_file(path)
    except (ValueError, FileNotFoundError) as error:
        return MarketAudit(None, {"file": path.name, "error": str(error)})
    if frame.empty:
        counts["error"] = "No recorded market candles"
    return MarketAudit(frame, counts)

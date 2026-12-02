"""Keep both reporting children on the same complete generation of minute results."""

import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def pin_analysis_snapshot(source: Path, workspace: Path) -> Iterator[Path]:
    """Yield a private CSV snapshot and remove it even if a report child fails."""
    # Copy once before starting either child. Atomic replacement of the source
    # while plotting cannot make the figures disagree with the summary.
    with TemporaryDirectory(dir=workspace) as temporary:
        snapshot = Path(temporary) / "q1_analysis_output.csv"
        shutil.copyfile(source, snapshot)
        yield snapshot

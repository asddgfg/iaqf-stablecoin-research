"""Compatibility entry point for callers of the original study pipeline."""

from pathlib import Path

from iaqf.config import DATA_DIR, RESULTS_DIR
from iaqf.workflow.study import StudyWorkflow


def run_pipeline(
    data_dir: Path = DATA_DIR, output_dir: Path = RESULTS_DIR, *, offline: bool = False
) -> None:
    """Run the complete study with the original arguments and return contract."""
    StudyWorkflow().run(data_dir, output_dir, offline=offline)

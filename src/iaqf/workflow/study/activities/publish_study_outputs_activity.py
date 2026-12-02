"""Commit one complete generation of the research artifacts."""

from pathlib import Path

from iaqf.config import MARKETS
from iaqf.reporting.figures import FIGURE_FILENAMES
from iaqf.workflow.publication import publish_results

_TABLES = (
    "missing_report.csv",
    "basis_output.csv",
    "q1_basis_dataset.csv",
    "q1_analysis_output.csv",
    "q1_summary.csv",
)


def publish_study_outputs(staged: Path, output_dir: Path) -> None:
    """Require every clean market, table and figure before replacing a study.

    A child that returns early without writing its product must not leave a mix
    of two study runs in the user's results directory. Verify the private stage,
    then let the shared file publisher perform replacement and rollback.
    """
    groups = {
        "cleaned": MARKETS.values(),
        "tables": _TABLES,
        "figures": FIGURE_FILENAMES,
    }
    missing = [
        str(Path(group) / name)
        for group, names in groups.items()
        for name in names
        if not (staged / group / name).is_file()
    ]
    if missing:
        raise ValueError(f"Incomplete study output: {', '.join(missing)}")
    publish_results(staged, output_dir)

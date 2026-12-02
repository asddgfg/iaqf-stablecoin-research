"""Exercise the study's own safety checks independently of its child workflows."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from iaqf.config import MARKETS
from iaqf.reporting.figures import FIGURE_FILENAMES
from iaqf.workflow.study.activities.publish_study_outputs_activity import (
    publish_study_outputs,
)
from iaqf.workflow.study.activities.validate_study_paths_activity import (
    validate_study_paths,
)


class StudyActivityTests(unittest.TestCase):
    """The study owner knows the final output path and the complete deliverable set."""

    def test_raw_and_cleaned_alias_is_rejected(self) -> None:
        """Resolve equivalent paths before checking an overlap with generated markets."""
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "results"
            validate_study_paths(Path(temporary) / "raw", output)
            with self.assertRaisesRegex(ValueError, "raw inputs"):
                validate_study_paths(output / "figures" / ".." / "cleaned", output)

    def test_missing_figure_preserves_previous_outputs(self) -> None:
        """A silently skipped figure fails the commit even when every table exists."""
        with TemporaryDirectory() as temporary:
            stage, results = Path(temporary) / "stage", Path(temporary) / "results"
            for folder, files in (
                ("cleaned", MARKETS.values()),
                (
                    "tables",
                    [
                        "missing_report.csv",
                        "basis_output.csv",
                        "q1_basis_dataset.csv",
                        "q1_analysis_output.csv",
                        "q1_summary.csv",
                    ],
                ),
                ("figures", FIGURE_FILENAMES[:-1]),
            ):
                (stage / folder).mkdir(parents=True)
                for name in files:
                    (stage / folder / name).write_bytes(b"new")
            (results / "tables").mkdir(parents=True)
            previous = results / "tables/q1_summary.csv"
            previous.write_bytes(b"old")
            with self.assertRaises(ValueError) as error:
                publish_study_outputs(stage, results)
            self.assertIn(FIGURE_FILENAMES[-1], str(error.exception))
            self.assertEqual(previous.read_bytes(), b"old")
            self.assertFalse((results / "figures").exists())

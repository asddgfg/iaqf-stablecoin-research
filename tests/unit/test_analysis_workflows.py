"""Check that downstream workflows restart from their published inputs."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from iaqf.analysis import analyze_bases, read_prepared_dataset, summarize_bases
from iaqf.analysis.artifacts import read_analyzed_minutes
from iaqf.config import MARKETS
from iaqf.utils.csv_io import atomic_write_csv
from iaqf.workflow.analysis import BasisAnalysisWorkflow, MarketAlignmentWorkflow
from iaqf.workflow.reporting import (
    FigureGenerationWorkflow,
    PeriodSummaryWorkflow,
    ResearchReportingWorkflow,
)


class AnalysisWorkflowTests(unittest.TestCase):
    """Exercise durable CSV boundaries and coherent multi-product publication."""

    def test_wrong_checkpoint_reports_its_path_and_missing_fields(self):
        """Supplying a raw-like or incomplete file fails before any output is published."""
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / "wrong.csv"
            output = Path(scratch) / "results"
            path.write_text("datetime,close\n2023-03-10,100\n", encoding="utf-8")
            for workflow, field in (
                (BasisAnalysisWorkflow(), "cb_usd_volume"),
                (PeriodSummaryWorkflow(), "regime"),
            ):
                with self.subTest(workflow=type(workflow).__name__):
                    with self.assertRaises(ValueError) as caught:
                        workflow.run(path, output)
                    self.assertIn(str(path), str(caught.exception))
                    self.assertIn(field, str(caught.exception))
                    self.assertFalse(output.exists())

    def test_children_restart_from_files_without_raw_snapshots(self):
        """Materializing the checkpoints retains price precision and nullable flags."""
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            cleaned = root / "cleaned"
            dates = pd.date_range("2023-03-10", periods=3, freq="min", tz="UTC")
            precise_close = 123.45678901234567
            for market, filename in MARKETS.items():
                prices = [precise_close, 99.0, 100.0]
                volumes = [1.0, 1.0, 1.0]
                if market == "bs_usdc":
                    prices[1] = float("nan")
                    volumes[1] = 0.0
                frame = pd.DataFrame(
                    {"datetime": dates, market: prices, f"{market}_volume": volumes}
                )
                if market in {"bs_usdc", "cb_usdc"}:
                    frame[f"{market}_range"] = [0.2, float("nan"), 0.1]
                atomic_write_csv(frame, cleaned / filename)

            panel = MarketAlignmentWorkflow().run(cleaned, root / "alignment")
            aligned = pd.read_csv(panel, float_precision="round_trip")
            self.assertEqual(aligned.at[0, "bs_usdc"], precise_close)
            self.assertTrue((panel.parent / "basis_output.csv").is_file())
            expected = analyze_bases(read_prepared_dataset(panel))
            minute_file = BasisAnalysisWorkflow().run(panel, root / "analysis")
            restarted = read_analyzed_minutes(minute_file)
            pd.testing.assert_frame_equal(restarted, expected, check_exact=True)
            self.assertTrue(pd.isna(restarted.at[1, "exceeds_cost_usdc_usd"]))

            summary = PeriodSummaryWorkflow().run(minute_file, root / "summary")
            reference = atomic_write_csv(summarize_bases(expected), root / "ref.csv")
            self.assertEqual(summary.read_bytes(), reference.read_bytes())
            self.assertFalse((root / "summary" / "figures").exists())

    def test_report_children_share_a_snapshot_across_analysis_replacement(self):
        """Replacing the source between children cannot mix versions in one report."""
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            analysis = root / "analysis.csv"
            output = root / "results"
            analysis.write_bytes(b"generation one")

            def summarize(snapshot: Path, stage: Path) -> None:
                """Record the first child's input before another analysis supersedes it."""
                (stage / "tables").mkdir()
                (stage / "tables" / "q1_summary.csv").write_bytes(snapshot.read_bytes())
                replacement = root / "next.csv"
                replacement.write_bytes(b"generation two")
                replacement.replace(analysis)

            def draw(snapshot: Path, stage: Path) -> None:
                """Record the chart child's view without constructing test artwork."""
                (stage / "figures").mkdir()
                (stage / "figures" / "test.jpg").write_bytes(snapshot.read_bytes())

            with (
                patch.object(PeriodSummaryWorkflow, "run", side_effect=summarize),
                patch.object(FigureGenerationWorkflow, "run", side_effect=draw),
            ):
                ResearchReportingWorkflow().run(analysis, output)
            self.assertEqual(analysis.read_bytes(), b"generation two")
            self.assertEqual(
                (output / "tables" / "q1_summary.csv").read_bytes(), b"generation one"
            )
            self.assertEqual(
                (output / "figures" / "test.jpg").read_bytes(), b"generation one"
            )

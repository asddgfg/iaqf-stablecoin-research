"""Exercise workflow-owned activities at their actual file and data boundaries."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from iaqf.analysis import prepare_q1_dataset
from iaqf.config import MARKETS
from iaqf.reporting.figures import FIGURE_FILENAMES, make_plots_q1
from iaqf.utils.csv_io import atomic_write_csv
from iaqf.workflow.analysis.basis_analysis.activities.calculate_minute_bases_activity import (
    calculate_minute_bases,
)
from iaqf.workflow.analysis.basis_analysis.activities.write_minute_analysis_activity import (
    write_minute_analysis,
)
from iaqf.workflow.analysis.market_alignment.activities.align_market_minutes_activity import (
    align_market_minutes,
)
from iaqf.workflow.analysis.market_alignment.activities.read_cleaned_markets_activity import (
    read_cleaned_markets,
)
from iaqf.workflow.analysis.market_alignment.activities.write_aligned_dataset_activity import (
    write_aligned_dataset,
)
from iaqf.workflow.analysis.market_alignment.activities.write_market_overview_activity import (
    write_market_overview,
)
from iaqf.workflow.reporting.figure_generation import FigureGenerationWorkflow
from iaqf.workflow.reporting.figure_generation.activities.draw_bitstamp_usdc_usd_basis_activity import (
    draw_bitstamp_usdc_usd_basis,
)
from iaqf.workflow.reporting.period_summary.activities.summarize_periods_activity import (
    summarize_periods,
)
from iaqf.workflow.reporting.period_summary.activities.write_period_summary_activity import (
    write_period_summary,
)
from iaqf.workflow.reporting.research_reporting.activities.pin_analysis_snapshot_activity import (
    pin_analysis_snapshot,
)
from tests.fixtures import write_snapshots


class DownstreamActivityTests(unittest.TestCase):
    """Check activity inputs, canonical result paths and cleanup after failures."""

    def test_alignment_activities_preserve_unobserved_utc_minutes(self) -> None:
        """A gap survives alignment and remains missing in both independently saved tables."""
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            cleaned = root / "cleaned"
            dates = pd.to_datetime(["2023-03-10T00:00Z", "2023-03-10T00:02Z"])
            for alias, filename in MARKETS.items():
                rows = pd.DataFrame(
                    {"datetime": dates, alias: [10.0, 10.5], f"{alias}_volume": [1, 2]}
                )
                if alias in {"bs_usdc", "cb_usdc"}:
                    rows[f"{alias}_range"] = [0.01, 0.02]
                atomic_write_csv(rows, cleaned / filename)
            aligned = align_market_minutes(read_cleaned_markets(cleaned))
            self.assertEqual(len(aligned), 3)
            self.assertTrue(pd.isna(aligned.at[1, "bu_usdt"]))
            for writer, filename in (
                (write_market_overview, "basis_output.csv"),
                (write_aligned_dataset, "q1_basis_dataset.csv"),
            ):
                saved = writer(aligned, root)
                self.assertEqual(saved, root / "tables" / filename)
                rows = pd.read_csv(saved)
                self.assertEqual(len(rows), 3)
                self.assertTrue(rows.iloc[1].drop("datetime").isna().all())

    def test_measurement_and_summary_activities_accept_persisted_inputs(self) -> None:
        """A fee-breach denominator uses the two traded minutes of a three-minute checkpoint."""
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            raw = root / "raw"
            write_snapshots(raw)
            dataset = atomic_write_csv(prepare_q1_dataset(raw), root / "panel.csv")
            minutes = calculate_minute_bases(dataset)
            analysis = write_minute_analysis(minutes, root / "detail")
            self.assertEqual(analysis.name, "q1_analysis_output.csv")
            summary = summarize_periods(analysis)
            pair = summary.loc[
                summary["comparison"].eq("usdc_usd_bitstamp")
                & summary["period"].eq("full")
            ].iloc[0]
            self.assertEqual(pair["grid_minutes"], 3)
            self.assertEqual(pair["eligible_minutes"], 2)
            self.assertEqual(pair["breach_pct_of_eligible"], 100.0)
            self.assertTrue(write_period_summary(summary, root / "report").is_file())

    def test_individual_chart_activity_only_writes_its_numbered_jpeg(self) -> None:
        """Figure 3 needs only its own time/basis fields and creates no sibling figures."""
        with TemporaryDirectory() as scratch:
            directory = Path(scratch) / "figures"
            minutes = pd.DataFrame(
                {
                    "datetime": pd.date_range(
                        "2023-03-10", periods=3, freq="min", tz="UTC"
                    ),
                    "pct_basis_usdc_usd_bitstamp": [0.01, float("nan"), -0.03],
                }
            )
            jpeg = draw_bitstamp_usdc_usd_basis(minutes, directory)
            self.assertEqual(jpeg.name, FIGURE_FILENAMES[2])
            self.assertEqual(list(directory.iterdir()), [jpeg])
            self.assertTrue(jpeg.read_bytes().startswith(b"\xff\xd8"))

    def test_pinned_report_input_is_removed_on_child_failure(self) -> None:
        """A failed child cannot leak its pinned CSV into the published report."""
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            source = root / "analysis.csv"
            source.write_bytes(b"old")
            with self.assertRaisesRegex(RuntimeError, "child failed"):
                with pin_analysis_snapshot(source, root) as pinned:
                    replacement = root / "next.csv"
                    replacement.write_bytes(b"new")
                    replacement.replace(source)
                    self.assertEqual(pinned.read_bytes(), b"old")
                    raise RuntimeError("child failed")
            self.assertEqual(list(root.iterdir()), [source])
            self.assertEqual(source.read_bytes(), b"new")

    def test_legacy_in_memory_entry_uses_the_same_chart_sequence(self) -> None:
        """The existing DataFrame API delegates to the same drawing code as file-based runs."""
        minutes = pd.DataFrame()
        with patch.object(FigureGenerationWorkflow, "draw_into") as draw:
            make_plots_q1(minutes, "relative-figures")
        draw.assert_called_once_with(minutes, Path("relative-figures"))

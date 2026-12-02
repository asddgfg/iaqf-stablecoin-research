"""Orchestrate two reporting children from one fixed analysis generation."""

from pathlib import Path

from iaqf.workflow.publication import staged_results

from ..figure_generation import FigureGenerationWorkflow
from ..period_summary import PeriodSummaryWorkflow
from .activities.pin_analysis_snapshot_activity import pin_analysis_snapshot


class ResearchReportingWorkflow:
    """Commit period statistics and eight figures as one report."""

    def run(self, analysis_path: Path, output_dir: Path) -> None:
        """Run both children on a pinned CSV before any public results are replaced."""
        with staged_results(output_dir) as staged:
            with pin_analysis_snapshot(analysis_path, staged) as snapshot:
                PeriodSummaryWorkflow().run(snapshot, staged)
                FigureGenerationWorkflow().run(snapshot, staged)

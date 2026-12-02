"""Coordinate event-period statistics and their saved research table."""

from pathlib import Path

from iaqf.workflow.publication import staged_results

from .activities.summarize_periods_activity import summarize_periods
from .activities.write_period_summary_activity import write_period_summary


class PeriodSummaryWorkflow:
    """Summarize eligible paired prices for the full study and each event period."""

    def run(self, analysis_path: Path, output_dir: Path) -> Path:
        """Publish only the summary table from the saved per-minute observations."""
        summary = summarize_periods(analysis_path)
        with staged_results(output_dir) as staged:
            path = write_period_summary(summary, staged)
        return output_dir / path.relative_to(staged)

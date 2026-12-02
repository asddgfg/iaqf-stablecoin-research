"""Build minute-level quote differences from an existing aligned panel."""

from pathlib import Path

from iaqf.workflow.publication import staged_results

from .activities.calculate_minute_bases_activity import calculate_minute_bases
from .activities.write_minute_analysis_activity import write_minute_analysis


class BasisAnalysisWorkflow:
    """Coordinate basis measurement and checkpoint publication."""

    def run(self, dataset_path: Path, output_dir: Path) -> Path:
        """Publish minute results after validating and analyzing the saved panel."""
        minutes = calculate_minute_bases(dataset_path)
        with staged_results(output_dir) as staged:
            analysis = write_minute_analysis(minutes, staged)
        return output_dir / analysis.relative_to(staged)

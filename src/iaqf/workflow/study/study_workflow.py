"""Compose the independently runnable workflows for the March 2023 study."""

import logging
from pathlib import Path

from iaqf.config import DATA_DIR, RESULTS_DIR
from iaqf.workflow.analysis.basis_analysis import BasisAnalysisWorkflow
from iaqf.workflow.analysis.market_alignment import MarketAlignmentWorkflow
from iaqf.workflow.market_data.data_cleaning import DataCleaningWorkflow
from iaqf.workflow.market_data.raw_data_download import RawDataDownloadWorkflow
from iaqf.workflow.publication import result_workspace
from iaqf.workflow.reporting.research_reporting import ResearchReportingWorkflow

from .activities.publish_study_outputs_activity import publish_study_outputs
from .activities.validate_study_paths_activity import validate_study_paths

LOGGER = logging.getLogger(__name__)


class StudyWorkflow:
    """Own the dependency order and publication boundary of a complete study."""

    def run(
        self,
        data_dir: Path = DATA_DIR,
        output_dir: Path = RESULTS_DIR,
        *,
        offline: bool = False,
    ) -> Path:
        """Build artifacts from six snapshots and return their published directory.

        Acquisition populates a reusable source cache. Everything derived from
        that cache is built privately. If a later child fails, the previously
        published study survives. A failed raw audit still exposes its diagnosis.
        """
        data_dir, output_dir = Path(data_dir), Path(output_dir)
        validate_study_paths(data_dir, output_dir)
        LOGGER.info("Checking six raw market snapshots")
        RawDataDownloadWorkflow().run(data_dir, offline=offline)
        with result_workspace(output_dir) as staged:
            LOGGER.info("Cleaning candles and auditing the six markets")
            cleaned = DataCleaningWorkflow().run(
                data_dir,
                staged,
                diagnostic_path=output_dir / "tables" / "missing_report.csv",
            )
            LOGGER.info("Aligning cleaned markets on UTC minutes")
            dataset = MarketAlignmentWorkflow().run(cleaned, staged)
            LOGGER.info("Calculating minute-level quote differences and fee thresholds")
            analysis = BasisAnalysisWorkflow().run(dataset, staged)
            LOGGER.info("Building the period summary and report figures")
            ResearchReportingWorkflow().run(analysis, staged)
            publish_study_outputs(staged, output_dir)
        LOGGER.info("Study results written to %s", output_dir.resolve())
        return output_dir

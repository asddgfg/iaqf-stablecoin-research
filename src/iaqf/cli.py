"""Rebuild the March 2023 BTC quote-currency study from six market snapshots."""

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from iaqf.config import DATA_DIR, RESULTS_DIR


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse workflow-specific inputs, including the original option-only study command."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    if not tokens or (tokens[0].startswith("-") and tokens[0] not in {"-h", "--help"}):
        tokens.insert(0, "study")
    parser = argparse.ArgumentParser(prog="iaqf-study", description=__doc__)
    commands = parser.add_subparsers(dest="workflow", required=True)
    output = argparse.ArgumentParser(add_help=False)
    output.add_argument(
        "--output-dir", type=Path, default=RESULTS_DIR, help="results directory"
    )
    raw = argparse.ArgumentParser(add_help=False)
    raw.add_argument("--data-dir", type=Path, help="directory of raw market CSVs")

    study = commands.add_parser(
        "study", parents=[raw, output], help="run the complete study"
    )
    study.add_argument(
        "--offline", action="store_true", help="require the six local snapshots"
    )
    download = commands.add_parser(
        "download", parents=[raw], help="acquire all six raw markets"
    )
    # A fresh historical download can differ from the archive supplied with the paper.
    mode = download.add_mutually_exclusive_group()
    mode.add_argument(
        "--offline", action="store_true", help="only check for missing files"
    )
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="fetch all six again (default: data/downloaded)",
    )
    commands.add_parser(
        "audit", parents=[raw, output], help="audit the six raw markets"
    )
    commands.add_parser(
        "clean", parents=[raw, output], help="audit and clean each raw market"
    )
    align = commands.add_parser(
        "align", parents=[output], help="align the six cleaned series on UTC minutes"
    )
    align.add_argument("--cleaned-dir", type=Path, help="default: OUTPUT_DIR/cleaned")
    analyze = commands.add_parser(
        "analyze", parents=[output], help="calculate minute-level basis statistics"
    )
    analyze.add_argument(
        "--dataset", type=Path, help="default: OUTPUT_DIR/tables/q1_basis_dataset.csv"
    )
    for command, description in (
        ("summary", "write the period summary"),
        ("figures", "draw the eight report figures"),
        ("report", "publish the period summary and figures together"),
    ):
        report = commands.add_parser(command, parents=[output], help=description)
        report.add_argument(
            "--analysis",
            type=Path,
            help="default: OUTPUT_DIR/tables/q1_analysis_output.csv",
        )
    args = parser.parse_args(tokens)
    if hasattr(args, "data_dir") and args.data_dir is None:
        args.data_dir = (
            DATA_DIR.parent / "downloaded"
            if getattr(args, "refresh", False)
            else DATA_DIR
        )
    return args


def run_selected_workflow(args: argparse.Namespace) -> Path:
    """Start the selected child directly and load only its required domain modules."""
    if args.workflow == "study":
        from iaqf.workflow.study import StudyWorkflow

        return StudyWorkflow().run(args.data_dir, args.output_dir, offline=args.offline)
    if args.workflow == "download":
        from iaqf.workflow.market_data.raw_data_download import (
            RawDataDownloadWorkflow,
        )

        RawDataDownloadWorkflow().run(
            args.data_dir, offline=args.offline, refresh=args.refresh
        )
        return args.data_dir
    if args.workflow == "audit":
        from iaqf.workflow.market_data.data_quality_audit import (
            DataQualityAuditWorkflow,
        )

        return DataQualityAuditWorkflow().run(args.data_dir, args.output_dir)
    if args.workflow == "clean":
        from iaqf.workflow.market_data.data_cleaning import (
            DataCleaningWorkflow,
        )

        return DataCleaningWorkflow().run(args.data_dir, args.output_dir)
    if args.workflow == "align":
        from iaqf.workflow.analysis.market_alignment import (
            MarketAlignmentWorkflow,
        )

        cleaned = args.cleaned_dir or args.output_dir / "cleaned"
        return MarketAlignmentWorkflow().run(cleaned, args.output_dir)
    if args.workflow == "analyze":
        from iaqf.workflow.analysis.basis_analysis import BasisAnalysisWorkflow

        dataset = args.dataset or args.output_dir / "tables" / "q1_basis_dataset.csv"
        return BasisAnalysisWorkflow().run(dataset, args.output_dir)

    analysis = args.analysis or args.output_dir / "tables" / "q1_analysis_output.csv"
    if args.workflow == "summary":
        from iaqf.workflow.reporting.period_summary import (
            PeriodSummaryWorkflow,
        )

        return PeriodSummaryWorkflow().run(analysis, args.output_dir)
    if args.workflow == "figures":
        from iaqf.workflow.reporting.figure_generation import (
            FigureGenerationWorkflow,
        )

        return FigureGenerationWorkflow().run(analysis, args.output_dir)
    from iaqf.workflow.reporting.research_reporting import (
        ResearchReportingWorkflow,
    )

    ResearchReportingWorkflow().run(analysis, args.output_dir)
    return args.output_dir


def main(argv: Sequence[str] | None = None) -> int:
    """Run the requested workflow and return a shell-compatible exit status."""
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        product = run_selected_workflow(args)
        logging.getLogger(__name__).info(
            "%s complete: %s", args.workflow, product.resolve()
        )
    except (OSError, ValueError, RuntimeError) as error:
        logging.getLogger(__name__).error("%s", error)
        return 1
    return 0

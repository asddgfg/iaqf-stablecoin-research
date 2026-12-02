"""Check individual market-data activity contracts without invoking parent workflows."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import pandas as pd

from iaqf.config import MARKETS
from iaqf.data.validation import DataValidator
from iaqf.workflow.market_data.data_cleaning.activities.finalize_cleaned_batch_activity import (
    finalize_cleaned_batch,
)
from iaqf.workflow.market_data.data_quality_audit.activities.assemble_quality_audit_activity import (
    assemble_quality_audit,
)
from iaqf.workflow.market_data.data_quality_audit.activities.read_market_audit_activity import (
    read_market_audit,
)
from iaqf.workflow.market_data.data_quality_audit.activities.write_quality_audit_activity import (
    write_quality_audit,
)
from iaqf.workflow.market_data.exchange_download.activities.fetch_raw_market_activity import (
    fetch_raw_market,
)
from iaqf.workflow.market_data.exchange_download.activities.validate_downloaded_market_activity import (
    validate_downloaded_market,
)
from iaqf.workflow.market_data.market_data_cleaning.activities.normalize_market_minutes_activity import (
    normalize_market_minutes,
)
from iaqf.workflow.market_data.market_data_cleaning.activities.write_market_checkpoint_activity import (
    write_market_checkpoint,
)
from iaqf.workflow.market_data.raw_data_download.activities.plan_market_downloads_activity import (
    plan_market_downloads,
)
from tests.fixtures import write_snapshots


class MarketDataActivityTests(unittest.TestCase):
    """Exercise activity inputs, outputs, and failure effects using local fixtures."""

    def setUp(self) -> None:
        """Build six raw markets and an isolated destination for each test."""
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raw = Path(temp.name) / "raw"
        self.output = Path(temp.name) / "results"
        write_snapshots(self.raw)

    def test_inventory_groups_only_missing_symbols_by_exchange(self) -> None:
        """Plan one missing symbol for each affected venue and retain all six outputs."""
        for alias in ("bs_usdc", "bu_usdt"):
            (self.raw / MARKETS[alias]).unlink()
        plan = plan_market_downloads(self.raw, offline=False, refresh=False)
        self.assertEqual(
            plan.requested, {"bitstamp": ("BTC/USDC",), "binanceus": ("BTC/USDT",)}
        )
        self.assertEqual(tuple(p.name for p in plan.files), tuple(MARKETS.values()))

    def test_download_activities_require_exchange_provenance(self) -> None:
        """A successful fetch is still rejected if its saved artifact contains legacy rows."""
        path = self.raw / MARKETS["cb_usd"]
        downloader = Mock()
        downloader.fetch_raw_pair.return_value = path
        snapshot = fetch_raw_market(downloader, "coinbase", "BTC/USD")
        downloader.fetch_raw_pair.assert_called_once_with("BTC/USD")
        validator = DataValidator(data_dir=self.raw)
        with self.assertRaisesRegex(ValueError, path.name):
            validate_downloaded_market(validator, snapshot)
        frame = pd.read_csv(path)
        frame["is_observed"] = True
        frame.to_csv(path, index=False)
        validate_downloaded_market(validator, snapshot)

    def test_audit_activities_report_multiple_defects_without_losing_good_frames(
        self,
    ) -> None:
        """Retain the good frame, report a bad schema and absent file, and publish diagnostics."""
        good = self.raw / MARKETS["cb_usd"]
        damaged = self.raw / MARKETS["bs_usdc"]
        missing = self.raw / MARKETS["bu_usdt"]
        damaged.write_text("bad_column\n1\n", encoding="utf-8")
        missing.unlink()
        validator = DataValidator(data_dir=self.raw)
        reports = {
            "cb_usd": read_market_audit(validator, good),
            "bs_usdc": read_market_audit(validator, damaged),
            "bu_usdt": read_market_audit(validator, missing),
        }
        batch = assemble_quality_audit(reports)
        self.assertEqual(set(batch.frames), {"cb_usd"})
        self.assertIs(batch.frames["cb_usd"], reports["cb_usd"].candles)
        self.assertEqual(batch.failed_files, (damaged.name, missing.name))
        self.assertEqual(
            batch.audit["file"].tolist(),
            sorted(p.name for p in (good, damaged, missing)),
        )
        dest = self.output / "tables/missing_report.csv"
        self.assertEqual(write_quality_audit(batch.audit, dest, self.raw), dest)
        self.assertTrue(dest.is_file())
        with self.assertRaisesRegex(ValueError, "outside"):
            write_quality_audit(batch.audit, good, self.raw)

    def test_normalization_and_persistence_keep_gaps_distinct_from_zero_volume(
        self,
    ) -> None:
        """Use separate tasks for in-memory normalization and protected checkpoint writing."""
        market = "bs_usdc"
        raw_file = self.raw / MARKETS[market]
        source = pd.read_csv(raw_file).iloc[[2, 0]]
        original = source.copy(deep=True)
        normalized = normalize_market_minutes(market, source, raw_file)
        pd.testing.assert_frame_equal(source, original)
        self.assertEqual(len(normalized), 3)
        self.assertEqual(normalized.at[0, market], 101)
        self.assertTrue(pd.isna(normalized.at[1, market + "_volume"]))
        self.assertEqual(normalized.at[2, market + "_volume"], 0)
        self.assertTrue(pd.isna(normalized.at[2, market]))
        destination = write_market_checkpoint(market, normalized, raw_file, self.output)
        self.assertEqual(destination, self.output / raw_file.name)
        with self.assertRaisesRegex(ValueError, "outside"):
            write_market_checkpoint(market, normalized, raw_file, self.raw)

    def test_incomplete_batch_never_receives_its_quality_report(self) -> None:
        """A failed or missing child leaves the clean-batch completion activity uncommitted."""
        audit = pd.DataFrame({"file": list(MARKETS.values())})
        with self.assertRaisesRegex(ValueError, MARKETS["cb_usd"]):
            finalize_cleaned_batch(self.output, audit)
        self.assertFalse((self.output / "tables/missing_report.csv").exists())
        cleaned = self.output / "cleaned"
        cleaned.mkdir(parents=True)
        for name in MARKETS.values():
            (cleaned / name).write_text("datetime,price\n", encoding="utf-8")
        result = finalize_cleaned_batch(self.output, audit)
        pd.testing.assert_frame_equal(pd.read_csv(result), audit)

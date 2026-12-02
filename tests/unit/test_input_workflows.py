"""Exercise sparse acquisition, clean-market handoffs and batch isolation offline."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import pandas as pd

from iaqf.config import DATA_DIR, MARKETS, PAIRS
from iaqf.data.downloader import DataDownloader
from iaqf.workflow.market_data.data_cleaning import DataCleaningWorkflow
from iaqf.workflow.market_data.data_quality_audit import (
    DataQualityAuditWorkflow,
)
from iaqf.workflow.market_data.raw_data_download import RawDataDownloadWorkflow
from tests.fixtures import write_snapshots


class InputWorkflowTests(unittest.TestCase):
    """Use an isolated six-market archive and no real exchange connections."""

    def setUp(self):
        """Prepare separate raw and output roots for each workflow invocation."""
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.raw = Path(workspace.name) / "raw"
        self.output = Path(workspace.name) / "results"
        write_snapshots(self.raw)

    def test_raw_acquisition_preserves_gaps_and_zero_volume_prints(self):
        """The raw artifact contains exactly the two unique prints delivered by CCXT."""
        client = Mock()
        first = 1_677_628_800_000
        first_bar = [first, 100, 103, 99, 101, 0]
        third_bar = [first + 120_000, 101, 105, 97, 102, 5]
        client.fetch_ohlcv.return_value = [third_bar, first_bar, first_bar]
        downloaded = DataDownloader(
            "coinbase", self.raw, exchange=client
        ).fetch_raw_pair("BTC/USD", "2023-03-01T00:00:00Z", "2023-03-01T00:02:00Z")
        raw = pd.read_csv(downloaded)
        self.assertEqual(raw["timestamp"].tolist(), [first, first + 120_000])
        self.assertEqual(raw["volume"].tolist(), [0, 5])
        self.assertEqual(raw["is_observed"].tolist(), [True, True])

        cleaned = DataCleaningWorkflow().run(self.raw, self.output)
        price = pd.read_csv(cleaned / downloaded.name, nrows=3)
        self.assertTrue(price.loc[:1, "cb_usd"].isna().all())
        self.assertEqual(price.at[0, "cb_usd_volume"], 0)
        self.assertTrue(pd.isna(price.at[1, "cb_usd_volume"]))
        self.assertEqual(price.at[2, "cb_usd"], 102)
        audit = pd.read_csv(self.output / "tables/missing_report.csv").set_index("file")
        market = audit.loc[downloaded.name]
        self.assertEqual(market.observed_rows, 2)
        self.assertEqual(market.zero_volume_rows, 1)
        self.assertEqual(market.missing, market.expected - 2)
        self.assertEqual(len(pd.read_csv(downloaded)), 2)

    def test_live_refresh_is_one_batch_and_offline_preserves_the_cache(self):
        """Failure on the final venue cannot replace earlier successful downloads."""
        initial = {path.name: path.read_bytes() for path in self.raw.glob("*.csv")}
        calls = []
        fail_last = True

        def fetch(client, symbol):
            """Simulate new observed candles and an outage on the final venue."""
            calls.append((client.exchange_name, symbol))
            if fail_last and len(calls) == len(MARKETS):
                raise ConnectionError("exchange offline")
            name = f"{client.exchange_name}_{symbol.replace('/', '_')}.csv"
            target = client.data_dir / name
            frame = pd.read_csv(self.raw / name)
            frame["is_observed"] = True
            frame["volume"] = 20
            frame.to_csv(target, index=False)
            return target

        def initialize(client, name, data_dir):
            """Build the test downloader without constructing an HTTP client."""
            client.exchange_name, client.data_dir = name, data_dir

        with (
            patch.object(DataDownloader, "__init__", initialize),
            patch.object(DataDownloader, "fetch_raw_pair", fetch),
            self.assertRaisesRegex(ConnectionError, "exchange offline"),
        ):
            RawDataDownloadWorkflow().run(self.raw, refresh=True)
        self.assertEqual(calls, [(v, sym) for v, syms in PAIRS.items() for sym in syms])
        self.assertEqual(
            initial, {path.name: path.read_bytes() for path in self.raw.glob("*.csv")}
        )
        # After recovery a retry publishes all refreshed markets together.
        fail_last = False
        calls.clear()
        with (
            patch.object(DataDownloader, "__init__", initialize),
            patch.object(DataDownloader, "fetch_raw_pair", fetch),
        ):
            refreshed = RawDataDownloadWorkflow().run(self.raw, refresh=True)
        self.assertEqual(len(calls), len(MARKETS))
        self.assertTrue(all(p.read_bytes() != initial[p.name] for p in refreshed))
        with patch.object(DataDownloader, "__init__", side_effect=AssertionError):
            found = RawDataDownloadWorkflow().run(self.raw, offline=True)
        self.assertEqual({p.name for p in found}, set(MARKETS.values()))

    def test_page_retries_are_bounded_and_only_for_transient_reads(self):
        """Retry the same window after a timeout; bad symbols fail immediately."""
        from ccxt.base.errors import BadSymbol, NetworkError, RequestTimeout

        client, sleeper = Mock(), Mock()
        downloader = DataDownloader(
            "coinbase", self.raw, exchange=client, sleeper=sleeper
        )
        start = "2023-03-01T00:00:00Z"
        bar = [1_677_628_800_000, 100, 100, 100, 100, 1]
        client.fetch_ohlcv.side_effect = [NetworkError("connection reset"), [bar]]
        path = downloader.fetch_raw_pair("BTC/USD", start, start)
        self.assertEqual(
            client.fetch_ohlcv.call_args_list[0], client.fetch_ohlcv.call_args_list[1]
        )
        sleeper.assert_called_once_with(1)
        saved = path.read_bytes()
        client.reset_mock()
        sleeper.reset_mock()
        client.fetch_ohlcv.side_effect = RequestTimeout("still unavailable")
        with self.assertRaises(RequestTimeout):
            downloader.fetch_raw_pair("BTC/USD", start, start)
        self.assertEqual(client.fetch_ohlcv.call_count, 3)
        self.assertEqual([c.args[0] for c in sleeper.call_args_list], [1, 2])
        client.reset_mock()
        sleeper.reset_mock()
        client.fetch_ohlcv.side_effect = BadSymbol("unsupported")
        with self.assertRaises(BadSymbol):
            downloader.fetch_raw_pair("BTC/USD", start, start)
        client.fetch_ohlcv.assert_called_once()
        sleeper.assert_not_called()
        self.assertEqual(path.read_bytes(), saved)

    def test_standalone_audit_does_not_materialize_cleaned_markets(self):
        """An audit-only run exposes six market reports and leaves raw files unchanged."""
        original = {p.name: p.read_bytes() for p in self.raw.glob("*.csv")}
        result = DataQualityAuditWorkflow().run(self.raw, self.output)
        self.assertEqual(result, self.output / "tables/missing_report.csv")
        self.assertEqual(len(pd.read_csv(result)), len(MARKETS))
        self.assertFalse((self.output / "cleaned").exists())
        self.assertEqual(
            original, {p.name: p.read_bytes() for p in self.raw.glob("*.csv")}
        )

    def test_unsupported_live_pair_identifies_market_and_preserves_cause(self):
        """At the workflow boundary, label a terminal adapter error for CLI output."""
        from ccxt.base.errors import BadSymbol

        (self.raw / MARKETS["bu_usdc"]).unlink()
        reason = BadSymbol("historical candles unavailable")
        with (
            patch.object(DataDownloader, "__init__", return_value=None),
            patch.object(DataDownloader, "fetch_raw_pair", side_effect=reason),
            self.assertRaisesRegex(
                RuntimeError, "binanceus BTC/USDC: historical candles unavailable"
            ) as caught,
        ):
            RawDataDownloadWorkflow().run(self.raw)
        self.assertIs(caught.exception.__cause__, reason)
        self.assertFalse((self.raw / MARKETS["bu_usdc"]).exists())

    def test_unsafe_live_refresh_and_cleaning_destinations_are_rejected(self):
        """Protect the source evidence from explicit refreshes or output path collisions."""
        with patch.object(DataDownloader, "__init__", side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, "separate data directory"):
                RawDataDownloadWorkflow().run(DATA_DIR, refresh=True)
            with self.assertRaisesRegex(ValueError, "offline"):
                RawDataDownloadWorkflow().run(self.raw, refresh=True, offline=True)
        workflow = DataCleaningWorkflow()
        with self.assertRaisesRegex(ValueError, "outside"):
            workflow.run(self.raw, self.raw)
        with self.assertRaisesRegex(ValueError, "outside"):
            workflow.run(
                self.raw, self.output, diagnostic_path=self.raw / MARKETS["cb_usd"]
            )

    def test_invalid_raw_schema_preserves_clean_batch_and_publishes_diagnostic(self):
        """An unreadable schema is actionable without publishing five partial inputs."""
        workflow = DataCleaningWorkflow()
        cleaned = workflow.run(self.raw, self.output)
        original = {p.name: p.read_bytes() for p in cleaned.glob("*.csv")}
        damaged = self.raw / MARKETS["bu_usdc"]
        damaged.write_text("timestamp,volume\n100,1\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, damaged.name):
            workflow.run(self.raw, self.output)
        self.assertEqual(
            original, {p.name: p.read_bytes() for p in cleaned.glob("*.csv")}
        )
        audit = pd.read_csv(self.output / "tables/missing_report.csv").set_index("file")
        self.assertIn("lacks required columns", audit.at[damaged.name, "error"])

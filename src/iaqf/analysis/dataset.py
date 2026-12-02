"""Build one aligned panel for both the market overview and the published study."""

from pathlib import Path

import pandas as pd

from iaqf.config import DATA_DIR, MARKETS
from iaqf.data.cleaning import load_pair, utc_minute_keys
from iaqf.data.cleaning import traded_minutes as traded_minutes

from .comparisons import DATASET_COMPARISONS


def align_minutes(markets: list[pd.DataFrame]) -> pd.DataFrame:
    """Align independent markets on the complete UTC grid spanned by the inputs."""
    if not markets:
        raise ValueError("At least one market is required for alignment")
    series = [market.set_index("datetime") for market in markets]
    if any(not market.index.is_unique for market in series):
        raise ValueError("A market has duplicate UTC minutes")
    # An empty minute on Bitstamp must not discard a Binance.US/Coinbase pair.
    aligned = pd.concat(series, axis="columns", join="outer", sort=True)
    minutes = pd.date_range(aligned.index.min(), aligned.index.max(), freq="min")
    return aligned.reindex(minutes).rename_axis("datetime").reset_index()


def read_cleaned_market(path: Path, market: str) -> pd.DataFrame:
    """Load one cleaning-workflow artifact with its eligible prices and volumes.

    The CSV writer emits shortest round-trippable decimals. Use the matching
    parser so materializing a cleaned checkpoint does not change price differences
    by a few units in the last place.
    """
    columns = ["datetime", market, f"{market}_volume"]
    if market in {"bs_usdc", "cb_usdc"}:
        columns.append(f"{market}_range")
    try:
        frame = pd.read_csv(path, usecols=columns, float_precision="round_trip")
    except ValueError as error:
        raise ValueError(f"{path}: invalid cleaned market CSV: {error}") from error
    if frame.empty:
        raise ValueError(f"{path}: the cleaned market contains no minutes")
    frame["datetime"] = utc_minute_keys(frame["datetime"], str(path))
    return frame[columns]


def assemble_q1_dataset(markets: list[pd.DataFrame]) -> pd.DataFrame:
    """Align already-cleaned markets, then add the five signed price differences."""
    frame = align_minutes(markets)
    for pair in DATASET_COMPARISONS:
        frame[pair.difference_column] = pair.price_difference(frame)
    return frame


def prepare_q1_dataset(data_dir: str | Path = DATA_DIR) -> pd.DataFrame:
    """Read each source once and return the aligned prices, volumes and pairwise bases."""
    markets = [
        load_pair(
            filename, name, data_dir, include_range=name in {"bs_usdc", "cb_usdc"}
        )
        for name, filename in MARKETS.items()
    ]
    return assemble_q1_dataset(markets)


def overview_from_dataset(dataset: pd.DataFrame) -> pd.DataFrame:
    """Build the overview from prepared closes without rereading source candles.

    Its two cross-venue columns use Coinbase BTC/USD and Coinbase BTC/USDC
    as the reference legs. The within-Binance.US comparison is in the Q1 table.
    """
    columns = {market: Path(filename).stem for market, filename in MARKETS.items()}
    overview = dataset[["datetime", *columns]].rename(columns=columns)
    overview["basis_USDT_USD"] = dataset["bu_usdt"] - dataset["cb_usd"]
    overview["basis_USDT_USDC"] = dataset["bu_usdt"] - dataset["cb_usdc"]
    return overview


def read_prepared_dataset(
    path: str | Path, raw_dir: str | Path | None = None
) -> pd.DataFrame:
    """Read a saved panel, rebuilding old volume-free panels from their raw candles.

    A caller can supply an explicit raw directory for restarts. When reading
    an archived flat project, its six source files live in the adjacent data folder.
    """
    path = Path(path)
    panel = pd.read_csv(path)
    required = {f"{name}_volume" for name in MARKETS} | {
        "cb_usdc_range",
        "bs_usdc_range",
    }
    if required.issubset(panel):
        missing = sorted({"datetime", *MARKETS}.difference(panel.columns))
        if missing:
            raise ValueError(f"{path}: missing alignment columns: {', '.join(missing)}")
        if panel.empty:
            raise ValueError(f"{path}: the alignment checkpoint contains no minutes")
        return panel
    source = Path(raw_dir) if raw_dir is not None else path.parent / "data"
    if not all((source / name).is_file() for name in MARKETS.values()):
        missing = sorted(required.difference(panel.columns))
        raise ValueError(
            f"{path}: missing alignment columns: {', '.join(missing)}. "
            "For a legacy panel, supply the six source candle files."
        )
    return prepare_q1_dataset(source)

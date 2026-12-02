# Bitcoin pricing during the March 2023 USDC depeg

This IAQF Student Competition research project asks how much the price of one bitcoin differed depending on whether it was quoted in USD, USDC or USDT. It compares six one-minute market series from Binance.US, Bitstamp and Coinbase over March 1–21, 2023, including the weekend of Silicon Valley Bank’s failure.

**The largest differences were in USDC-quoted prices.** During March 10–12 there were 499 minutes with positive volume in all six series. In those same minutes, the median price difference was +1.66% for BTC/USDC relative to BTC/USD on Bitstamp and −3.15% for BTC/USDT relative to BTC/USDC on Binance.US. The cross-venue BTC/USDT basis against Coinbase dollars was −0.57%. Holding the venue fixed in the first two comparisons helps identify which quote currency weakened.

![Bitcoin quoted in USDT on Binance.US and in USDC on Bitstamp, both relative to the Coinbase USD price](results/figures/q1_plot2_driver_comparison.jpg)

Circle disclosed that $3.3 billion of USDC reserves were held at Silicon Valley Bank, about 8% of the total. This provides an explanation for the USDC discount. The BTC candles measure relative prices and cannot by themselves identify a bank deposit or attribute a BTC price move to the bank failure. [Circle disclosure](https://www.circle.com/pressroom/3-3-billion-of-usdc-reserve-risk-removed-dollar-de-peg-closes) · [Federal Reserve event study](https://www.federalreserve.gov/econres/notes/feds-notes/in-the-shadow-of-bank-run-lessons-from-the-silicon-valley-bank-failure-and-its-impact-on-stablecoins-20251217.html)

[Research paper (PDF)](reports/stablecoin_research_report.pdf) · [简体中文报告 (PDF)](reports/stablecoin_research_report.zh-CN.pdf) · [Period summaries (CSV)](results/tables/q1_summary.csv) · [繁體中文執行指南](docs/guide.zh-Hant.md)

## Reproduce the study

On Windows, double-click `run-study.cmd` to rebuild the study from the bundled snapshots. For a fresh checkout, install Python 3.12 with the Windows Python launcher and connect to the internet for the initial package installation. Subsequent runs work offline.

Use Python 3.12 in a virtual environment. Run these commands from the repository root in Windows PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m iaqf --offline
.\.venv\Scripts\python -m unittest discover -s tests -v
```

For macOS or Linux, use the following commands.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m iaqf --offline
.venv/bin/python -m unittest discover -s tests -v
```

The full run uses the six snapshots under `data/raw/`, saves cleaned market data under `results/cleaned/`, then rebuilds five CSVs under `results/tables/` and eight JPEGs under `results/figures/`. Start with `results/tables/q1_summary.csv`. Git tracks the summary, audit and figures. It ignores cleaned snapshots and the three minute-level tables. To keep another run separate, use `study --output-dir PATH` or supply that directory to each downstream command. For `download`, `--data-dir` selects the raw destination.

## Workflows

`study` is the default parent workflow. Its download child groups the requested markets by exchange and calls an exchange workflow for each venue. Its cleaning child audits the six raw files, then calls a market cleaning workflow for each snapshot. Alignment and analysis consume those outputs in sequence. The reporting workflow runs separate summary and figure workflows on the same analyzed minutes. [Study workflow](src/iaqf/workflow/study/study_workflow.py) · [Download workflow](src/iaqf/workflow/market_data/raw_data_download/raw_data_download_workflow.py) · [Cleaning workflow](src/iaqf/workflow/market_data/data_cleaning/data_cleaning_workflow.py)

Each of the 11 workflows has its own package. The `*_workflow.py` module orders its activities and child workflows. Its `activities/` subpackage holds one function per `*_activity.py` file. For example, the single-market cleaner owns these files under `src/iaqf/workflow/market_data/`.

```text
market_data_cleaning/
├── market_data_cleaning_workflow.py
└── activities/
    ├── normalize_market_minutes_activity.py
    └── write_market_checkpoint_activity.py
```

The cleaner first normalizes the UTC minutes and masks prices from minutes without trades, then writes the market checkpoint. A parent that needs a cleaned market calls this child workflow. Shared candle rules, basis calculations, plotting utilities and atomic writes remain in the domain and utility packages. To change the chart comparing Bitstamp BTC/USDC with BTC/USD, start with its drawing activity. [Single-market cleaner](src/iaqf/workflow/market_data/market_data_cleaning/market_data_cleaning_workflow.py) · [Bitstamp figure activity](src/iaqf/workflow/reporting/figure_generation/activities/draw_bitstamp_usdc_usd_basis_activity.py)

Each CLI workflow below can be run on its own once its inputs exist.

| Command | Reads | Produces |
| --- | --- | --- |
| `download` | Market catalog and existing raw files | The missing raw market CSVs. Use `download --refresh` to request all six from the exchanges in `data/downloaded/`. |
| `audit` | Six raw OHLCV snapshots | The raw-data quality audit at `results/tables/missing_report.csv` |
| `clean` | Six raw OHLCV snapshots | Runs the audit child workflow and writes six cleaned market CSVs in `results/cleaned/` |
| `align` | Six cleaned market CSVs | `q1_basis_dataset.csv` and the price overview `basis_output.csv` in `results/tables/` |
| `analyze` | `q1_basis_dataset.csv` | `q1_analysis_output.csv` containing minute-level basis comparisons and fee thresholds |
| `summary` | `q1_analysis_output.csv` | `q1_summary.csv` with period statistics |
| `figures` | `q1_analysis_output.csv` | Eight report JPEGs under `results/figures/` |
| `report` | `q1_analysis_output.csv` | The period summary and eight figures |

After installation, from the repository root in Windows PowerShell:

```powershell
.\.venv\Scripts\python -m iaqf study --offline
.\.venv\Scripts\python -m iaqf figures
```

The second command redraws the figures from the saved analysis. To start with an existing checkpoint in another directory, pass `--cleaned-dir PATH` to `align`, `--dataset FILE` to `analyze`, or `--analysis FILE` to `summary`, `figures` or `report`. Use `--output-dir PATH` to choose where that command writes.

To investigate fresh exchange responses for the configured March 2023 window, run `python -m iaqf download --refresh` in the activated environment, then `python -m iaqf study --offline --data-dir data/downloaded --output-dir new-results`. Use `download --refresh --data-dir PATH` to choose a separate download directory. Exchange access and historical coverage determine whether the refresh succeeds. The supplied snapshots reproduce the paper.

All workflows and activities run synchronously in a local Python process. Saved CSVs are the restart points for individual commands. The project follows Temporal's workflow, child-workflow and activity design concepts. Temporal's service-backed execution, event-history replay and worker queues require a Temporal deployment. [Activities](https://docs.temporal.io/activities) · [Child Workflows](https://docs.temporal.io/child-workflows)

## Data and interpretation

The six OHLCV snapshots supplied with the study each cover 30,240 UTC minutes. The original files include filled minutes and have no observation flag. On Bitstamp, BTC/USDC had zero volume in 28,072 minutes. Each comparison therefore requires positive volume and valid closing prices on both legs in the same minute. Different pairs can have different sample sizes. The 499-minute figures above use the intersection of all six markets. The downloadable period summary uses each pair’s own eligible minutes. [Snapshot directory](data/raw/) · [Data quality audit](results/tables/missing_report.csv)

The signed basis is `(left BTC price − right BTC price) / right BTC price`. A positive Bitstamp BTC/USDC basis means that one BTC cost more units of USDC than USD. Individual fills within a minute can occur at different times. Fee bands sum two assumed taker fees and exclude bid–ask spreads, slippage and funding costs.

## Project guide

| Location | Contents |
| --- | --- |
| [src/iaqf/workflow/](src/iaqf/workflow/) | Parent workflow in `study/` and child workflow packages under `market_data/`, `analysis/` and `reporting/`, each with its own `activities/` |
| [src/iaqf/analysis/](src/iaqf/analysis/) | BTC quote comparisons, event windows and summary statistics |
| [src/iaqf/reporting/](src/iaqf/reporting/) | The eight figures used in the paper |
| [tests/](tests/) | Offline unit and integration tests, including partial downloads and failed output publication |
| [reports/](reports/) | Main paper in PDF and editable Word format, with the original strategy note in a separate supplement |

The reproducible workflow covers the March 2023 event study. The separate strategy note describes its own longer-period analysis. The [Chinese guide](docs/guide.zh-Hant.md) includes a short calculation for checking the three matched-minute medians directly from the regenerated detail CSV.

# BTC 報價與穩定幣研究

本專案使用 2023 年 3 月 1 至 21 日的 UTC 分鐘行情，比較 BTC 在 USD、USDC 和 USDT 市場的報價。用隨附的六份市場快照可以離線重建五份 CSV 及報告的八張圖。

GitHub 收錄六份原始行情、研究報告、八張圖、統計摘要及資料品質表。清洗後的快照和三份分鐘明細可用下列離線指令重建，Git 會自動忽略這些衍生 CSV。[English overview](../README.md) · [简体中文研究报告](../reports/stablecoin_research_report.zh-CN.pdf)

## 安裝與重現

Windows 可直接雙擊專案根目錄的 `run-study.cmd`。它會讀取 `data/raw/` 的六份快照，並在完成後顯示結果路徑。先看 `results/tables/q1_summary.csv` 的分期摘要，八張圖在 `results/figures/`。在新電腦首次執行時，請先安裝 Python 3.12 和 Windows Python 啟動器，並連網讓腳本建立環境及安裝套件。之後可以離線重跑。

在專案根目錄使用 Python 3.12 和獨立虛擬環境。Windows PowerShell 指令如下。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m iaqf --offline
.\.venv\Scripts\python -m unittest discover -s tests -v
```

macOS 或 Linux 可用 `python3.12 -m venv .venv` 建立環境，並用 `.venv/bin/python` 執行後三個指令。安裝一次後，測試及使用隨附快照的分析均可離線執行。啟用虛擬環境後也可使用 `iaqf-study --offline`。若 Windows 應用程式控制攔截安裝器產生的命令列啟動檔，使用上方的 Python 模組入口即可。原先的 `pip install -r requirements.txt` 與 `python main.py --offline` 會使用同一套設定和入口。

預設讀取 `data/raw/`，將結果寫入 `results/`。使用可編輯安裝時，預設路徑以這份專案為準。只安裝程式 wheel 時，請從含有研究資料的目錄執行，或明確指定路徑。例如 `python -m iaqf --offline --data-dir ./data/raw --output-dir ./new-results`。省略 `--offline` 時，流程只向交易所補取缺少的交易對。重現本報告請使用隨附快照。

## 目錄

```text
iaqf-stablecoin-research/
├── pyproject.toml              套件、版本、依賴、CLI 與 Ruff 設定
├── src/iaqf/
│   ├── cli.py                  命令列參數與結束狀態
│   ├── config.py               市場清單、UTC 期間、路徑與費率假設
│   ├── data/                   CCXT 下載、K 線與資料品質檢查
│   ├── analysis/               分鐘對齊、報價差、分期統計
│   ├── reporting/              畫圖與圖表定義
│   ├── utils/                  共用 CSV 寫入、UTC 時間與觀測標記
│   └── workflow/
│       ├── study/              完整研究的父工作流和專用活動
│       ├── market_data/        下載、審核和清洗，每個工作流各有一個資料夾
│       ├── analysis/           市場對齊與分鐘基差分析兩個工作流
│       ├── reporting/          分期摘要、圖表及報告三個工作流
│       └── publication.py      發布結果及還原失敗的寫入
├── data/raw/                   六份隨附的市場快照
├── data/downloaded/            線上重新下載六個市場時的預設目錄
├── results/
│   ├── cleaned/                清洗後的六份行情，供對齊工作流讀取
│   ├── tables/                 資料品質、對齊後的輸入、分析明細與摘要
│   └── figures/                圖 1 至圖 8，依主報告圖號命名
├── reports/                    Word 與 PDF 主報告
│   └── supplement/             原附的獨立策略研究文件
└── tests/
    ├── unit/                   資料、計算與寫入行為
    └── integration/            CLI 與整個工作流程
```

## 執行完整研究或單一工作流

`study` 是預設的父工作流。取得原始資料時，下載工作流按交易所分組，交給各交易所的子工作流取得所需快照。清洗工作流先執行品質檢查，再逐一呼叫單一市場的清洗子工作流。市場對齊、分鐘分析完成後，報告工作流分別呼叫分期摘要與圖表工作流。若下表所需的輸入檔已存在，就可以直接從該處開始執行。[研究父工作流](../src/iaqf/workflow/study/study_workflow.py) · [下載工作流](../src/iaqf/workflow/market_data/raw_data_download/raw_data_download_workflow.py) · [清洗工作流](../src/iaqf/workflow/market_data/data_cleaning/data_cleaning_workflow.py)

11 個工作流各有自己的資料夾。每個 `*_workflow.py` 決定活動和子工作流的執行順序，同層的 `activities/` 收錄這個工作流專用的活動，每個 `*_activity.py` 定義一個活動。例如，單一市場清洗工作流的目錄位於 `src/iaqf/workflow/market_data/`。

```text
market_data_cleaning/
├── market_data_cleaning_workflow.py
└── activities/
    ├── normalize_market_minutes_activity.py  整理 UTC 分鐘，標示有成交的價格
    └── write_market_checkpoint_activity.py   寫出該市場的清洗檔
```

父工作流透過子工作流的入口清洗一個市場。跨工作流共用的行情規則、基差計算、繪圖工具和檔案寫入函式分別集中在 `data/`、`analysis/`、`reporting/` 和 `utils/`。例如要調整 Bitstamp 的 BTC/USDC 相對 BTC/USD 基差圖，可直接開啟負責這張圖的活動檔案。[單一市場清洗工作流](../src/iaqf/workflow/market_data/market_data_cleaning/market_data_cleaning_workflow.py) · [Bitstamp 基差圖活動](../src/iaqf/workflow/reporting/figure_generation/activities/draw_bitstamp_usdc_usd_basis_activity.py)

| 指令 | 需要的資料 | 產物 |
| --- | --- | --- |
| `download` | 市場清單和已存在的原始檔 | 補取尚缺的市場快照。用 `download --refresh` 向交易所重新請求全部六份，預設寫入 `data/downloaded/`。 |
| `audit` | 六份原始行情 | 產出 `results/tables/missing_report.csv`，可單獨檢查原始資料品質。 |
| `clean` | 六份原始行情 | 呼叫品質檢查子工作流，將六份清洗後的行情寫入 `results/cleaned/`。 |
| `align` | 六份清洗後的行情 | 在 `results/tables/` 產出 `q1_basis_dataset.csv` 和價格概覽 `basis_output.csv`。 |
| `analyze` | `q1_basis_dataset.csv` | 寫出分鐘分析明細 `q1_analysis_output.csv`。 |
| `summary` | `q1_analysis_output.csv` | 寫出分期統計 `q1_summary.csv`。 |
| `figures` | `q1_analysis_output.csv` | 在 `results/figures/` 寫出八張圖。 |
| `report` | `q1_analysis_output.csv` | 重新產出分期摘要與八張圖。 |

在專案根目錄的 Windows PowerShell 執行以下指令。第一行重跑完整研究。第二行示範如何從剛產出的分鐘明細重新繪圖。

```powershell
.\.venv\Scripts\python -m iaqf study --offline
.\.venv\Scripts\python -m iaqf figures
```

想讀取其他目錄已存在的中間產物，可以指定 `align --cleaned-dir PATH` 或 `analyze --dataset FILE`。`summary`、`figures` 和 `report` 都接受 `--analysis FILE` 指向分鐘分析明細。搭配 `--output-dir PATH` 即可將結果寫到另一個目錄。

如要比較交易所現在提供的同一期間資料，可依序執行以下指令。下載需要連網，結果取決於交易所是否仍提供該段歷史資料。第二行把分析結果寫到 `new-results/`，便於和報告的原始結果比較。

```powershell
.\.venv\Scripts\python -m iaqf download --refresh
.\.venv\Scripts\python -m iaqf study --offline --data-dir .\data\downloaded --output-dir .\new-results
```

工作流負責安排執行順序，活動（activity）負責取回行情、讀寫 CSV 或繪圖等具體操作。整套研究在本機 Python 程序同步執行，可從已寫好的 CSV 重跑下游工作流。Temporal 的持久化執行、歷史回放和 Worker 任務佇列屬於 Temporal 服務提供的功能。本專案採用父工作流、子工作流與活動的職責劃分。[Temporal 活動](https://docs.temporal.io/activities) · [Temporal 子工作流](https://docs.temporal.io/child-workflows)

## 指標與樣本

相對基差為 `(左側 BTC 報價 − 右側 BTC 報價) / 右側 BTC 報價`。明細中的 `pct_basis_*` 是小數，例如 0.01 表示 1%。摘要中標為 `_pct` 的欄位已換算為百分數。每組基差只使用同一 UTC 分鐘內兩邊都有正成交量、有效正價格的資料，缺值代表該分鐘無法比較。舊快照缺乏補值標記，新下載的資料會透過 `is_observed` 區分交易所回應與程式補入的分鐘。

費率門檻採兩筆假設 taker 費用之和。Binance.US 與 Coinbase 為 0.70%，Bitstamp 與 Coinbase 為 1.00%，兩筆 Binance.US 為 0.20%，兩筆 Bitstamp 為 0.80%。摘要的超標比例以可比較的分鐘數為分母。資料只含 K 線，無法從門檻超標推算已扣除買賣價差及滑價的收入。

## 核對報告的結論

以下程式從明細選出 3 月 10 至 12 日六個市場同時有成交的 499 個分鐘，再分別計算 Bitstamp 的 USDC 對 USD、Binance.US 的 USDT 對 USDC，以及 Binance.US 的 USDT 對 Coinbase 的 USD 三項 BTC 報價基差。結果四捨五入後應為 +1.66%、−3.15%、−0.57%。

```python
import pandas as pd

minutes = pd.read_csv("results/tables/q1_analysis_output.csv")
markets = ["cb_usd", "cb_usdc", "bs_usd", "bs_usdc", "bu_usdt", "bu_usdc"]
bases = ["pct_basis_usdc_usd_bitstamp", "pct_basis_usdt_usdc", "pct_basis_usdt_usd"]
matched = minutes.loc[minutes["regime"].eq("stress")].dropna(subset=markets)
print(len(matched))
print(matched[bases].median().mul(100).round(2))
```

## 工程參考

- 套件從 `src/` 安裝，命令列、測試與外部 Python 程式使用相同匯入路徑。依賴與命令列入口集中在 `pyproject.toml`。[PyPA 套件配置](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) · [PyPA 專案設定](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- 函式說明記錄輸入限制、單位及錯誤處理。測試使用標準函式庫的測試探索、臨時目錄與模擬客戶端。[PEP 257](https://peps.python.org/pep-0257/) · [Python unittest](https://docs.python.org/3/library/unittest.html)
- OHLCV 欄位順序與時間單位遵循 CCXT 的介面。[CCXT 行情資料手冊](https://github.com/ccxt/ccxt/wiki/Manual#ohlcv-candlestick-charts)

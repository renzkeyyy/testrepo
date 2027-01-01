# PSE Stock Market Decision Support System (`stock-dss`)

**CCC181 — Application Development and Emerging Technologies (Culminating Project)**

An automated Philippine Stock Exchange (PSE) stock price retriever, Excel-backed database, and dark-themed desktop watchlist app built for a private PSE investor who previously updated daily stock prices manually in Excel (risking formula corruption).

---

## Key Features

- **Automated PSE Data Pipeline (`updater.py`)**
  - Connects to a self-hosted local Java **Phisix** microservice (`http://localhost:8080/stocks.json`), with automatic 3-tier fallback to the public Phisix API (`https://phisix-api3.appspot.com/stocks.json`) and direct PSE quotes (`frames.pse.com.ph`).
  - Uses the official PSE trading session date (`as_of`) so weekends and Philippine holidays are never mis-logged as fake trading sessions.
  - Automatically backfills missed weekday sessions (up to 30 weekdays) and prevents same-day duplicate rows.
  - Handles locked Excel workbooks (`PermissionError`) and missing/delisted tickers gracefully without corrupting data.
- **Formula-Safe Excel Backend (`test_data.xlsx`)**
  - `main` — Formula-protected summary sheet computed strictly from Phisix closing prices (`=RawData!D2`, `COUNTIF` logged days, `AVERAGEIF` historical average close, `vs. Average %`, and `ABOVE AVG / BELOW AVG` trend status). **Never overwritten by the Python pipeline.**
  - `RawData` — Isolated active watchlist snapshot (`Date`, `Company Name`, `Ticker Symbol`, `Last Traded Price`, `Percent Change`).
  - `History` — Append-only historical daily close log powering trend charts and archive viewing.
- **Desktop Watchlist & Trend Viewer (`app.py` + `launcher.py`)**
  - Launches as a standalone dark-themed desktop pop-up window (Edge/Chrome `--app` mode) served by Python's built-in `ThreadingHTTPServer`.
  - Live PSE market status (`PSE OPEN` / `PSE CLOSED` PHT), manual **Refresh**, 60-second background sync, **Search**, **All / Gainers / Losers** filter, **Sort**, **Historical Date Picker** (archive mode), **Add / Remove Stock** (CRUD directly into Excel), **CSV Export**, and interactive **Price Trend Chart** with 7D/14D/30D/60D/ALL ranges, **5D Moving Average**, cursor-anchored zoom, and pan.
- **Weekday 4:00 PM Automation (`scripts/setup_scheduler.ps1`)**
  - Registers a Windows Task Scheduler job (`PSE_Stock_DSS_Daily_Update`) to run `updater.py` automatically Monday–Friday at 4:00 PM PHT after PSE market close.

---

## Project Structure

```text
code_and_excel/
├── app.py                        # Local HTTP server & dark-theme desktop UI (v2)
├── launcher.py                   # Syncs workbook, starts app.py, opens desktop pop-up cleanly
├── updater.py                    # 3-tier PSE fetcher, History backfill, and Excel CRUD logic
├── test_data.xlsx                # Excel backend ('main' valuation, 'RawData', 'History')
├── requirements.txt              # Python dependencies (openpyxl, pandas, requests)
├── .gitignore                    # Excludes Python caches, Excel lock files (~$*.xlsx), logs
├── scripts/
│   ├── start_app.bat             # One-click desktop app launcher
│   ├── start_phisix.bat          # One-click local Java Phisix server launcher
│   ├── run_daily_update.bat      # Batch runner invoked by Windows Task Scheduler
│   └── setup_scheduler.ps1       # Registers/removes Mon–Fri 4:00 PM Windows Scheduled Task
├── tests/
│   └── test_stock_dss.py         # Automated unit & integration test suite (8 test cases)
└── docs/
    ├── SRS_and_RTM.md            # Software Requirements Specification & Traceability Matrix
    ├── FINAL_DIAGRAMS.md         # Final consistent system diagrams (all 9 diagram views)
    ├── AGILE_RECORDS.md          # Hybrid Scrumban backlog, sprints 1–4, pivots, DoD, retros
    ├── QA_TEST_AND_DEFECT_LOG.md # Test execution results, code inspection, defect & retest log
    └── prototype_v1/             # Preserved Sprint 3 Streamlit v1 prototype (for UI comparison)
```

---

## Quick Start (Setup & Run)

### Prerequisites
- **Python 3.11+** (recommended: Python 3.14) with `pip`
- **Microsoft Edge** or **Google Chrome** (for the desktop pop-up window)
- *(Optional, for self-hosted local API)* **Java 21 (Eclipse Temurin OpenJDK)** + **Apache Maven 3.6+** and the sibling [`phisix`](https://github.com/phisix-org/phisix) repository

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/renzkeyyy/testrepo.git
cd testrepo
pip install -r requirements.txt
```

### 2. *(Optional)* Start Local Java Phisix Server
If you want to serve PSE quotes locally from `http://localhost:8080/stocks.json`:
```bash
git clone https://github.com/phisix-org/phisix.git ../phisix
cd ../phisix
mvn appengine:run
```
*(Or double-click `scripts\start_phisix.bat`. If local Phisix is not running, `updater.py` automatically falls back to `https://phisix-api3.appspot.com/stocks.json` and PSE direct quotes.)*

### 3. Run the Desktop Application
```bash
python launcher.py
```
*(Or double-click `scripts\start_app.bat` on Windows.)*

### 4. Run Manual Data Sync Only
```bash
python updater.py
```

### 5. Enable Weekday 4:00 PM Automatic Updates (Windows)
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_scheduler.ps1
```
To verify or remove the scheduled task:
```powershell
schtasks /Query /TN "PSE_Stock_DSS_Daily_Update" /V /FO LIST
powershell -ExecutionPolicy Bypass -File .\scripts\setup_scheduler.ps1 -Remove
```

### 6. Run Automated Tests
```bash
python -m unittest discover -s tests -v
```

---

## Third-Party Resources & Licenses

| Component | Source / Author | License | Purpose |
| :--- | :--- | :--- | :--- |
| **Phisix** | [phisix-org/phisix](https://github.com/phisix-org/phisix) | Apache-2.0 / MIT (per upstream repo) | Local & public PSE REST JSON feed (`stocks.json`) |
| **openpyxl** | Eric Gazoni & Charlie Clark | MIT License | Reading & writing Excel `.xlsx` tabs without breaking formulas |
| **pandas** | NumFOCUS / pandas dev team | BSD-3-Clause | Tabular data parsing, normalization, and date sorting |
| **requests** | PSF / Requests contributors | Apache-2.0 | HTTP client for local Phisix, public Phisix, and PSE fallback |
| **Streamlit** *(v1 prototype only)* | Snowflake Inc. | Apache-2.0 | Used in Sprint 3 prototype (`docs/prototype_v1/`) before v2 refactor |

---

## Team Members
- **Bendanillo** — Client Communication, QA, GitHub & Integration
- **Paco (`joexuacrisnaeshpaco-ui`)** — UI/UX & Frontend Desktop Application
- **Verador** — Backend Pipeline & Excel Database Design

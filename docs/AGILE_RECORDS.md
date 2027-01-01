# Agile Development & Project Management Records

**Project:** PSE Stock Market Decision Support System (`stock-dss`)  
**Methodology:** **Hybrid Scrumban** (1-week structured Sprints for backend/data safety + continuous-flow Kanban with WIP limit = 3 for UI/UX enhancements), aligned with our strategy plan (`Copy-of-PSE-Data-Pipeline-Strategy.pdf`).

---

## 1. Team Roles & Responsibilities

| Member | Primary Role | Key Deliverables & Evidence |
| :--- | :--- | :--- |
| **Bendanillo (`renzkeyyy`)** | Client Communication, Backend Integration, QA & GitHub Maintainer | Repo setup, `updater.py` core & Phisix integration, Excel `RawData`/`History`/`main` formula protection, Windows Task Scheduler scripts, automated tests, PR merge & documentation. |
| **Paco (`joexuacrisnaeshpaco-ui`)** | UI/UX & Frontend Developer | Initial Streamlit v1 pop-up prototype (`docs/prototype_v1/`), full v2 dark-theme desktop UI (`app.py`, `launcher.py`, PR #1), 3-tier quote fallback, Watchlist CRUD modals, historical date picker, and cursor-anchored interactive chart. |
| **Verador** | Backend Design, System Diagrams & Documentation | SRS diagrams (`Use Case`, `ERD`, `Class`, `Activity`, `Sequence`, `Architecture`, `DFD`, `UI Flow`), Excel schema modeling, and verification support. |

---

## 2. Product Backlog (Epics & Prioritized User Stories)

| Epic | Priority | Story ID | Backlog Item | Target Sprint | Final Status |
| :--- | :---: | :--- | :--- | :---: | :---: |
| **Epic 1: Backend Data Ingestion** | High | US-01a | Initialize Excel workbook (`RawData` tab) & `openpyxl` writer | Sprint 1 | Done (`ec8ea54`) |
| **Epic 1: Backend Data Ingestion** | High | US-01b | Pivot from unstable `yfinance` to local Java **Phisix** microservice (`localhost:8080`) | Sprint 2 | Done (`cb9b315`) |
| **Epic 1: Backend Data Ingestion** | High | US-01c | Extract `% Change` and append deduplicated daily rows to `History` tab | Sprint 2 | Done (`3573824`, `b593f56`) |
| **Epic 1: Backend Data Ingestion** | High | US-01d | Add 3-tier live quote fallback (Local → Public Phisix → PSE Direct) & 30-day weekday backfill | Sprint 4 | Done (`1ce0420`) |
| **Epic 1: Backend Data Ingestion** | High | US-01e | Automate weekday 4:00 PM updates via Windows Task Scheduler | Sprint 5 | Done (`scripts/setup_scheduler.ps1`) |
| **Epic 3: System Resilience** | High | US-03a | Handle Excel `PermissionError` (locked workbook) & skip missing/delisted tickers safely | Sprint 1–2 | Done (`cb9b315`, `TC-03`, `TC-05`) |
| **Epic 3: System Resilience** | High | US-02a | Protect investor valuation formulas on `main` tab from backend overwrites | Sprint 1 & 5 | Done (`test_data.xlsx`, `TC-04`) |
| **Epic 3: System Resilience** | High | US-03b | Fix non-trading-day (weekend/holiday) duplicate date stamping using Phisix `as_of` | Sprint 5 | Done (`updater.py`, `TC-01`) |
| **Epic 2: Interactive UI Dashboard** | Medium | US-04a | Build v1 Streamlit desktop pop-up (`app.py` + `launcher.py`) with watchlist & trend modal | Sprint 3 | Done (archived in `docs/prototype_v1/`) |
| **Epic 2: Interactive UI Dashboard** | Medium | US-04b | Upgrade to v2 custom dark desktop app with search, gainers/losers filter, sort, date archive, 5D MA, zoom/pan | Sprint 4 | Done (PR #1: `ed14d02`, `1ce0420`, `06a5dac`) |
| **Epic 2: Interactive UI Dashboard** | Medium | US-05a | Add Watchlist CRUD (`+ Add Stock`, `Remove Stock`) & CSV Export | Sprint 4 | Done (PR #1: `1ce0420`) |
| **Epic 2: Interactive UI Dashboard** | Low | US-06 | Automated Market Cap, Shares Outstanding, Dividends scraping | Backlog | **Deferred (Out of Scope)** — handled via investor's Excel `main` tab |

---

## 3. Sprint Execution Log & Key Pivots

### Sprint 1 (Oct 21 – Oct 27, 2026) — Foundation & Safe Excel Write
- **Sprint Goal:** Establish GitHub repo, isolated `RawData` Excel tab, and safe `openpyxl` connectivity without corrupting workbook structure.
- **Completed:** Created repo, initialized `test_data.xlsx` and `updater.py` (`ec8ea54`), verified `PermissionError` handling, and evaluated `yfinance` for PSE tickers.
- **Risk Realized & Retrospective Action:** `yfinance` proved unreliable/incomplete for PSE symbols (matching Risk #1 in our Agile Plan). Decided to pivot to self-hosted **Phisix** (`phisix-org/phisix`) in Sprint 2.

### Sprint 2 (Nov 4 – Nov 10, 2026) — Phisix Integration & Historical Logging
- **Sprint Goal:** Replace `yfinance` with local Java Phisix microservice (`http://localhost:8080/stocks.json`), capture percent change, and persist time-series history.
- **Completed:** Integrated `requests` + Phisix JSON parsing (`cb9b315`), added percent-change extraction (`3573824`), implemented `History` sheet creation and same-day duplicate prevention (`b593f56`), updated Excel template (`5195c25`, `cf0eea5`).
- **Retrospective Action:** Tracking `test_data.xlsx` while ignoring `*.xlsx` in `.gitignore` required `git add -f` and caused friction; planned cleaner `.gitignore` + relative path loading for teammates.

### Sprint 3 (Nov 24 – Nov 30, 2026) — Relative Paths & Streamlit v1 Prototype
- **Sprint Goal:** Make `updater.py` portable across teammate machines and build the first interactive desktop pop-up UI.
- **Completed:** Fixed relative file path discovery (`e9622dd`), logged live PSE market snapshots (`67c242b`), and built the **v1 Streamlit pop-up UI** (`app.py` + `launcher.py`, preserved in `docs/prototype_v1/`) with Market Breadth strip, sorting, and clickable Equity Trend Overview chart modal.
- **Feedback / Retrospective:** Streamlit had noticeable 6–8 second startup lag for a quick pop-up and lacked watchlist editing, search/filters, and offline fallback if local Phisix wasn't running.

### Sprint 4 (Dec 1 – Dec 13, 2026) — v2 Desktop UI Rewrite & Resilient Fallback (PR #1)
- **Sprint Goal:** Deliver a fast, native-feeling desktop app with CRUD, search/filter, historical archive browsing, and resilient PSE fallback.
- **Completed (by Paco on branch `frontend`, PR #1):**
  - `ed14d02`: Built interactive desktop UI and historical date viewer.
  - `1ce0420`: Replaced Streamlit with Python `ThreadingHTTPServer` + custom dark UI, added 3-tier PSE quote fallback, 30-day missed-weekday backfill, Add/Remove stock CRUD, Search, Gainers/Losers filter, and CSV export.
  - `06a5dac`: Added cursor-anchored chart zoom, pan controls, 5D Moving Average, and zoomed labels.
- **Blocker Encountered:** Binary merge conflict on `test_data.xlsx` prevented one-click GitHub merge before the original Dec 14 deadline.

### Sprint 5 / Polish Sprint (Jan 1 – Jan 5, 2027) — Merge, QA, Automation & Alignment
- **Sprint Goal:** Resolve PR #1 merge conflict, close all diagram/rubric gaps, add automated tests, and prepare final documentation ahead of the Jan 6 extended deadline.
- **Completed:**
  - Merged PR #1 (`5ecbf66`) cleanly into `main`, preserving Paco's full commit history.
  - Fixed `updater.py` to stamp the official PSE `as_of` trading date (eliminating weekend/holiday duplicate rows) and cleaned company name typos.
  - Built a formula-driven **Investor Valuation Sheet** on the `main` tab to demonstrate formula preservation live.
  - Implemented **Windows Task Scheduler** automation (`scripts/setup_scheduler.ps1` + `run_daily_update.bat`, Mon–Fri 4:00 PM).
  - Built and executed automated unit/integration test suite (`tests/test_stock_dss.py`, 8/8 passed).
  - Produced aligned SRS/RTM, updated final diagrams, README, and QA defect/inspection logs.

---

## 4. Definition of Done (DoD)

Every increment was verified against our team's Definition of Done:
1. Code executes end-to-end without syntax or unhandled runtime errors.
2. Known failure paths (`PermissionError` locked workbook, offline local Phisix, missing/delisted tickers, invalid/duplicate symbols) are handled gracefully.
3. Only `RawData` and `History` tabs are modified by the pipeline; investor valuation formulas on `main` remain intact.
4. Changes are verified via automated tests (`unittest`) and manual live execution, and documented clearly.

---

## 5. Responsible AI Use Disclosure

AI coding assistants were used during development for UI styling refinement, refactoring boilerplate, test case scaffolding, and documentation formatting. Every AI-assisted change was:
- **Reviewed line-by-line** against our actual Excel schema (`RawData`, `History`, `main`) and Phisix JSON structure (`as_of`, `stocks[].price.amount`).
- **Executed and verified locally** against live PSE feeds (`phisix-api3.appspot.com`), Microsoft Excel, headless browser rendering, and our automated test suite (`tests/test_stock_dss.py`).
- **Corrected when discrepancies appeared** (for example, catching and fixing the weekend/holiday date-stamping defect and verifying `main` tab formula survival directly in Excel).

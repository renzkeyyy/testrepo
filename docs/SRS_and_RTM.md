# Software Requirements Specification (SRS) & Traceability Matrix (RTM)

**Project:** PSE Stock Market Decision Support System (`stock-dss`)  
**Course:** CCC181 — Application Development and Emerging Technologies  
**Version:** 2.0 (Final As-Built Specification, January 2027)

---

## 1. Purpose, Client Problem & Scope

- **Client / Intended User:** A private Philippine Stock Exchange (PSE) retail investor who tracks a personal stock watchlist in Microsoft Excel to compare live market prices against personal buy/fair-value targets.
- **Problem Statement:** Manually looking up daily PSE closing prices and typing them into a valuation workbook is repetitive, time-consuming, and carries a high risk of accidentally overwriting Excel valuation formulas. Early attempts with `yfinance` proved unstable for PSE tickers.
- **Solution Scope (Implemented):**
  1. Automated Python retrieval pipeline (`updater.py`) fetching PSE prices & daily percent changes from a local Java **Phisix** microservice with 3-tier fallback (`Local Phisix` → `Public Phisix` → `PSE Direct`).
  2. Formula-safe Excel storage (`test_data.xlsx`) that writes **only** to isolated `RawData` and `History` tabs while keeping the investor's `main` valuation formulas intact.
  3. Weekday 4:00 PM Windows Task Scheduler automation (`scripts/setup_scheduler.ps1`).
  4. Standalone dark-themed desktop pop-up UI (`app.py` + `launcher.py`) for watchlist monitoring, search/filter/sort, Add/Remove stock CRUD, historical date archive browsing, interactive trend charts (with 5-day moving average and zoom/pan), and CSV export.
- **Explicitly Out of Scope / Deferred (Honest Disclosure):**
  - *Market Cap, Shares Outstanding, Dividends, and Revenue scraping* (initially explored in Sprint 1–2 drafts/UI Flow v2) were **deferred** because Phisix provides price, percent change, and volume rather than corporate fundamentals. Fundamental valuation targets remain inside the investor's formula-protected `main` sheet in Excel, matching the Activity Diagram.
  - *User Accounts / Login Authentication* are **not applicable (N/A)** because this is a single-user, locally hosted desktop utility (`127.0.0.1`) with no multi-tenant backend, no stored brokerage credentials, and no external execution of stock trades.

---

## 2. User Stories (US)

| ID | User Story | Priority | Status |
| :--- | :--- | :---: | :---: |
| **US-01** | As a private PSE investor, I want daily PSE closing prices and percent changes fetched automatically after market close so that I do not have to enter prices manually. | High | Complete |
| **US-02** | As an investor, I want price updates written only to isolated `RawData` and `History` tabs so that my valuation formulas on the `main` tab are never corrupted. | High | Complete |
| **US-03** | As an investor, I want the pipeline to handle locked Excel files, offline local servers, and missing/delisted tickers gracefully so that a single error never breaks my workbook. | High | Complete |
| **US-04** | As an investor, I want a clean desktop pop-up UI to view my watchlist, filter gainers/losers, search tickers, inspect historical price trends, and browse past dates. | Medium | Complete |
| **US-05** | As an investor, I want to add or remove PSE stocks from my watchlist directly in the app and export watchlist snapshots to CSV so I can maintain my portfolio effortlessly. | Medium | Complete |

---

## 3. Functional Requirements (FR)

| ID | Requirement Statement | Related US | Status |
| :--- | :--- | :---: | :---: |
| **FR-01** | The system shall fetch PSE stock quotes (`symbol`, `name`, `price`, `percentChange`, and trading date `as_of`) in JSON format from the Phisix API. | US-01 | Complete |
| **FR-02** | The system shall attempt the local Java Phisix microservice (`localhost:8080`) first and automatically fall back to public Phisix mirrors (`phisix-api3.appspot.com`) and direct PSE quotes (`frames.pse.com.ph`) if unavailable. | US-01, US-03 | Complete |
| **FR-03** | The system shall update daily snapshots in the `RawData` worksheet and log new trading days into the `History` worksheet using the official PSE `as_of` date without creating same-day duplicates. | US-01, US-02 | Complete |
| **FR-04** | The system shall automatically backfill missed weekday trading sessions (up to 30 weekdays) into `History` when run after a gap. | US-01 | Complete |
| **FR-05** | The system shall never modify or overwrite formulas on the investor's `main` valuation worksheet. | US-02 | Complete |
| **FR-06** | The system shall gracefully handle `PermissionError` (workbook open in Excel) and skip missing/delisted tickers without writing null values or crashing. | US-03 | Complete |
| **FR-07** | The system shall allow the user to add valid PSE stocks to the watchlist via the UI, rejecting blank, malformed, or duplicate ticker symbols. | US-05 | Complete |
| **FR-08** | The system shall allow the user to remove stocks from `RawData` while preserving historical records in `History`. | US-05 | Complete |
| **FR-09** | The system shall display the watchlist in a desktop pop-up window with live PSE market status (`PSE OPEN`/`PSE CLOSED`), market breadth counts, search, gainers/losers filter, sorting, manual refresh, historical date picker, and CSV export. | US-04, US-05 | Complete |
| **FR-10** | The system shall render an interactive stock detail view showing period high, low, average, return, table view, 7D/14D/30D/60D/ALL timeframes, 5-day moving average, and cursor-anchored zoom/pan. | US-04 | Complete |
| **FR-11** | The system shall provide a Windows Task Scheduler setup script to automate weekday 4:00 PM execution of `updater.py`. | US-01 | Complete |
| **FR-12** | *(Deferred)* Fetch corporate fundamentals (Market Cap, Shares Outstanding, Dividends, Revenues) automatically. | — | Out of Scope (Excel `main` tab handles investor targets) |

---

## 4. Non-Functional Requirements (NFR)

| ID | Category | Measurable Requirement | Verification Method |
| :--- | :--- | :--- | :--- |
| **NFR-01** | Performance | Local workbook loading (`/api/stocks`) shall complete in under 1.0 second for standard watchlists (≤ 50 tickers). | Automated latency test (`TC-08`) |
| **NFR-02** | Reliability | Network outages, offline local Phisix server, and locked `.xlsx` files shall produce clear status/error messages without data loss or unhandled crashes. | Automated fault tests (`TC-02`, `TC-05`) |
| **NFR-03** | Security & Privacy | Application server shall bind strictly to `127.0.0.1` (localhost only), validate ticker symbols with strict regex (`^[A-Z0-9._-]+$`), and store zero personal credentials or brokerage secrets. | Code inspection & validation test (`TC-06`) |
| **NFR-04** | Usability | Desktop UI shall open cleanly as an app-mode window (`~916×729`) with high-contrast dark theme and one-click startup/shutdown (`Done` button terminates local server). | Manual UI verification (`MT-01`–`MT-04`) |

---

## 5. Acceptance Criteria (Given–When–Then)

- **AC-01 (Payload Parsing):** Given a valid Phisix JSON response with `as_of` and stock entries (including a malformed null-price item), when parsed by `updater.py`, then valid quotes and the exact `YYYY-MM-DD` trading date are extracted and null entries are ignored.
- **AC-02 (API Fallback):** Given `localhost:8080` is unreachable, when `fetch_live_quotes()` executes, then it seamlessly falls back to Public Phisix API and returns valid quotes with source `"Public Phisix"`.
- **AC-03 (No Duplicate History):** Given `update_workbook()` runs twice for the same PSE trading date, when `History` is inspected, then each ticker has exactly one row for that date.
- **AC-04 (Formula Safety):** Given the `main` tab contains Excel formulas referencing `RawData` (`=RawData!D2`, `=IF(...)`), when `update_workbook()` and `add_stock_to_workbook()` execute, then all formulas on `main` remain byte-for-byte intact.
- **AC-05 (Locked File):** Given `test_data.xlsx` is open/locked in Excel, when `update_workbook()` executes, then it catches `PermissionError`, returns `False`, and records `"Close test_data.xlsx"` in sync metadata.
- **AC-06 (Missing/Delisted Ticker):** Given a watchlist ticker is absent from the PSE feed, when `update_workbook()` runs, then that row is skipped without overwriting existing data with null.
- **AC-07 (Invalid Ticker Rejected):** Given an empty or malformed symbol (`"BAD$SYM!"`), when `add_stock_to_workbook()` is called, then it returns `(False, ...)` without modifying Excel.
- **AC-08 (Duplicate Ticker Rejected):** Given `"URC"` is already on `RawData`, when a user attempts to add `"urc"`, then the system rejects it with `"URC is already on your watchlist."`
- **AC-09 (Remove Preserves History):** Given `"URC"` exists in `RawData` and `History`, when removed via `remove_stock_from_workbook()`, then `"URC"` is deleted from `RawData` while all `History` rows remain intact.
- **AC-10 (UI & API Load):** Given a valid workbook, when `app.py` serves `/health`, `/api/stocks`, and `/`, then all return HTTP 200 and load in < 1.0 second.

---

## 6. Requirements Traceability Matrix (RTM)

| US | Req ID | Summary | Acceptance Criteria | Test Case(s) | Implementation Location | Supporting Diagrams |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| US-01 | **FR-01** | Fetch Phisix JSON & `as_of` date | AC-01 | `TC-01` | `updater.py` (`_parse_phisix_stocks`, `_extract_as_of_date`) | Context, DFD L1, API Integration, Sequence |
| US-01/03 | **FR-02** | 3-tier PSE quote fallback | AC-02 | `TC-02` | `updater.py` (`fetch_live_quotes`) | System Architecture, API Integration, Sequence |
| US-01/02 | **FR-03** | Update `RawData` & deduped `History` | AC-03 | `TC-03` | `updater.py` (`update_workbook`) | ERD, Activity, Sequence, DFD L1 |
| US-01 | **FR-04** | Missed-weekday backfill | AC-03 | Live sync (`MT-02`) | `updater.py` (`_backfill_missing_history`) | Sequence, API Integration, DFD L1 |
| US-02 | **FR-05** | Preserve `main` valuation formulas | AC-04 | `TC-04`, `MT-03` | `test_data.xlsx` (`main`), `updater.py` | ERD, Activity, Architecture |
| US-03 | **FR-06** | Handle `PermissionError` & missing tickers | AC-05, AC-06 | `TC-03`, `TC-05` | `updater.py` (`update_workbook`) | Sequence, Activity, API Integration |
| US-05 | **FR-07** | Add stock CRUD + validation | AC-07, AC-08 | `TC-06`, `MT-04` | `updater.py` (`add_stock_to_workbook`), `app.py` (`/api/watchlist/add`) | Use Case, UI Flow, DFD L1 |
| US-05 | **FR-08** | Remove stock preserving `History` | AC-09 | `TC-07`, `MT-04` | `updater.py` (`remove_stock_from_workbook`), `app.py` (`/api/watchlist/remove`) | Use Case, ERD, UI Flow |
| US-04/05 | **FR-09** | Desktop Watchlist UI, filter, archive, CSV | AC-10 | `TC-08`, `MT-01` | `app.py`, `launcher.py` | Use Case, Architecture, UI Screen Flow |
| US-04 | **FR-10** | Interactive Trend Chart (5D MA, zoom) | AC-10 | `MT-01` | `app.py` (embedded chart view) | Use Case, Activity, UI Screen Flow |
| US-01 | **FR-11** | Weekday 4:00 PM Task Scheduler | — | `MT-05` | `scripts/setup_scheduler.ps1`, `scripts/run_daily_update.bat` | Use Case, Context, Sequence, Architecture |
| US-04 | **NFR-01** | Load latency < 1.0s | AC-10 | `TC-08` | `app.py` (`_CACHE_STATE`, `load_workbook_payload`) | Architecture, Sequence |
| US-03 | **NFR-02** | Graceful error recovery | AC-02, AC-05 | `TC-02`, `TC-05` | `updater.py`, `app.py` | Sequence, API Integration |
| US-03/05 | **NFR-03** | Localhost-only binding & input regex | AC-07 | `TC-06`, Code Inspection | `app.py` (`127.0.0.1`), `updater.py` | Architecture, DFD L1 |
| US-04 | **NFR-04** | Clean desktop pop-up UX | — | `MT-01` | `launcher.py`, `app.py` | UI Screen Flow |

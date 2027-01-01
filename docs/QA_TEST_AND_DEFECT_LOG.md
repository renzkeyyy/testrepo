# Testing, Source Code Inspection & Defect Log

**Project:** PSE Stock Market Decision Support System (`stock-dss`)  
**Test Environment:** Windows 11, Python 3.14 (`openpyxl 3.1.5`, `pandas 3.0.6`, `requests 2.34.2`), Microsoft Edge, Microsoft Excel  
**Test Execution Date:** January 1, 2027

---

## 1. Automated Test Suite Results (`tests/test_stock_dss.py`)

Executed via:
```bash
python -m unittest discover -s tests -v
```
**Summary:** **8 / 8 PASSED** in **1.066 seconds** (`0` failures, `0` errors).

| Test ID | Linked Req / AC | Test Type | Scenario Tested | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **TC-01** | FR-01 / AC-01 | Unit | Parse Phisix JSON with `as_of` date and a null-price stock | Valid ticker parsed, null-price skipped, `as_of` = `2026-12-29` | Matched expected (`60.8`, `2026-12-29`) | **PASS** |
| **TC-02** | FR-02, NFR-02 / AC-02 | Integration | Local Phisix `:8080` throws `ConnectionError` | Automatically falls back to Public Phisix API and returns quotes | Source = `"Public Phisix"`, `URC` retrieved | **PASS** |
| **TC-03** | FR-03, FR-06 / AC-03, AC-06 | Integration | Run `update_workbook()` twice on same date with a missing/delisted ticker (`DELIST`) | `RawData` updated, `History` has 1 row (no duplicate), `DELIST` preserved untouched | Exactly 1 row for `(2026-12-29, URC)`; `DELIST` kept at `1.25` | **PASS** |
| **TC-04** | FR-05 (DoD) / AC-04 | Integration | Run `update_workbook()` + `add_stock_to_workbook("SM")` on workbook with formulas on `main` | Every formula on `main` (`=RawData!D2`, `=IF(...)`) remains intact | All formulas verified identical after write | **PASS** |
| **TC-05** | FR-06, NFR-02 / AC-05 | Fault / Negative | Simulate Excel holding a write lock (`PermissionError`) | Returns `False`, does not crash, records clear `"Close test_data.xlsx"` message | Returned `False`, error message recorded | **PASS** |
| **TC-06** | FR-07, NFR-03 / AC-07, AC-08 | Negative / Validation | Attempt to add `"BAD$SYM!"`, whitespace `"   "`, and duplicate `"urc"` | All 3 rejected with clear validation messages; Excel unchanged | All 3 returned `False` with exact messages | **PASS** |
| **TC-07** | FR-08 / AC-09 | Functional (CRUD) | Remove `"URC"` from watchlist via `remove_stock_from_workbook()` | `"URC"` removed from `RawData`; all `History` rows for `"URC"` preserved | Removed from `RawData`; retained in `History` | **PASS** |
| **TC-08** | FR-09, NFR-01 / AC-10 | Integration & Perf | Load workbook payload & call live HTTP `/health`, `/api/stocks`, `/` | Load < 1.0s; all endpoints return HTTP 200 with valid JSON/HTML | Passed in < 0.2s; HTTP 200 on all 3 routes | **PASS** |

---

## 2. Manual System & UI Verification Log

| Test ID | Linked Req | Scenario Executed | Observed Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **MT-01** | FR-09, FR-10, NFR-04 | Launch v2 desktop UI (`app.py`), verify watchlist, breadth counts, stock detail chart, 5D MA, and responsive rendering | Rendered cleanly in Edge app mode; watchlist shows 13 stocks, clicking `URC` opens interactive trend chart with KPIs & 5D MA | **PASS** |
| **MT-02** | FR-01, FR-02, FR-04 | Run `updater.py` live on Jan 1, 2027 (PH New Year holiday) against live `phisix-api3.appspot.com` | Backfilled 117 historical rows across 11 Dec trading sessions (`2026-12-14`..`2026-12-28`) and logged `2026-12-29` (`as_of`), total 273 clean rows | **PASS** |
| **MT-03** | FR-05 | Inspect `test_data.xlsx` in Microsoft Excel after live sync | `main` summary sheet recalculated latest closes, logged days (`COUNTIF`), historical average (`AVERAGEIF`), and `ABOVE AVG / BELOW AVG` status with zero broken formulas | **PASS** |
| **MT-04** | FR-07, FR-08 | Verify UI Add/Remove stock modals and search/gainers/losers/sort controls | Validated via HTTP routes & workbook state; duplicate & invalid inputs blocked | **PASS** |
| **MT-05** | FR-11 | Run `scripts/setup_scheduler.ps1` on Windows | Registered `PSE_Stock_DSS_Daily_Update` for Monday–Friday at `16:00` invoking `scripts/run_daily_update.bat` | **PASS** |

---

## 3. Source Code Inspection Record

| Inspection Area | Files Reviewed | Findings | Resolution |
| :--- | :--- | :--- | :--- |
| **Date & Session Integrity** | `updater.py` | Previously used local wall-clock `datetime.now()`, stamping weekends & holidays as fake trading sessions. | Updated to extract official `as_of` date from Phisix JSON (`_extract_as_of_date`, `_resolve_session_date`). |
| **Input Validation & Security** | `updater.py`, `app.py` | Confirmed ticker regex `^[A-Z0-9._-]+$`, HTTP server bound strictly to `127.0.0.1`, JSON body capped at 64 KB, no hardcoded secrets/credentials. | Passed inspection; documented localhost-only scope in SRS. |
| **Concurrency & File Safety** | `app.py`, `updater.py` | `_SYNC_LOCK` and `_CACHE_LOCK` serialize Excel writes and reload cache only on file mtime/size change; `PermissionError` caught cleanly. | Passed inspection; verified by `TC-05`. |
| **Repo Hygiene** | `.gitignore`, `requirements.txt` | `.gitignore` previously ignored `*.xlsx` (forcing `git add -f`) and duplicated `__pycache__/`; missing `requirements.txt`. | Cleaned `.gitignore` (ignores `~$*.xlsx` lock files while tracking `test_data.xlsx`); added `requirements.txt`. |

---

## 4. Defect Log & Retesting Evidence

| Defect ID | Severity | Description | Root Cause | Fix Applied | Retest Evidence | Status |
| :--- | :---: | :--- | :--- | :--- | :--- | :---: |
| **DEF-01** | High | Running `updater.py` on weekends or PH holidays (e.g., Dec 8 holiday, Dec 12 Saturday) logged duplicate closing prices under non-trading dates. | `updater.py` stamped `datetime.now()` instead of reading Phisix's `as_of` trading session timestamp. | Parsed `as_of` from Phisix payload in `_extract_as_of_date()` and cleaned 28 bogus holiday/weekend rows from `History`. | Re-ran live sync on Jan 1, 2027 (holiday) → stamped `2026-12-29` (`MT-02`); `TC-01` & `TC-03` PASS. | **Closed** |
| **DEF-02** | High | PR #1 (`joexuacrisnaeshpaco-ui:frontend`) could not merge cleanly into `main`. | Both `main` and `frontend` modified binary `test_data.xlsx` while `.gitignore` ignored `*.xlsx`. | Merged PR #1 cleanly (`5ecbf66`), resolved binary conflict keeping v2 workbook, and fixed `.gitignore`. | Clean `git log --graph` merge commit & `git status`; workbook opens cleanly in Excel & `app.py`. | **Closed** |
| **DEF-03** | Medium | Company names in Excel contained typos (`"Bank of Commers"`, `"D and L Industries DNL"`, trailing space `"Security Bank "`) and inconsistent header `"Last Traded price"`. | Manual entry typos in early workbook template. | Normalized all company names and headers across `RawData`, `History`, and `updater.py`. | Verified in `test_data.xlsx` and UI watchlist rendering (`MT-01`). | **Closed** |
| **DEF-04** | Medium | `main` tab in `test_data.xlsx` was blank, making it impossible to visually prove formula preservation during the demo. | Summary formulas had not been populated in the sample demo workbook. | Added 100% Phisix-derived formula summary sheet (`COUNTIF`, `AVERAGEIF`, `IF`) on `main` linked to `RawData` and `History`. | `TC-04` PASS + live sync (`MT-03`) confirmed all formulas intact and auto-recalculating. | **Closed** |
| **DEF-05** | Low | Running bare `python` on the development PC invoked Inkscape's bundled Python 3.11 (missing `openpyxl`/`pandas`/`requests`). | Inkscape's bin directory appeared earlier in Windows `PATH` than Python 3.14. | Added explicit Python 3.14 lookup in `scripts/start_app.bat` and `scripts/run_daily_update.bat`. | Tested scripts & Task Scheduler registration (`MT-05`) PASS. | **Closed** |

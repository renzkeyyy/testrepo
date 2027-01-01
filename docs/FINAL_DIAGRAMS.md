# Final System Design & Consistent Diagrams (As-Built v2)

> **Design Evolution Note (for CCC181 Video Sections 5 & 6):**  
> Our initial Sprint 1–3 diagrams (preserved in `../B stock market decision support system/`) modeled the **Streamlit v1 prototype** (`docs/prototype_v1/`). In Sprint 4 (PR #1) and our final polish sprint, we upgraded the UI to a faster standalone **Python `ThreadingHTTPServer` + dark HTML/CSS/JS desktop app**, added **Watchlist CRUD**, **Search/Filter/Archive/CSV Export**, **3-tier PSE API fallback**, **automated weekday 4:00 PM Task Scheduler scripts**, and a **formula-protected `main` Investor Valuation sheet**.  
> The 9 diagrams below are 100% consistent with the final code, SRS (`SRS_and_RTM.md`), and Excel workbook (`test_data.xlsx`).

---

## 1. Use Case Diagram (Updated — Typo Fixed & CRUD Added)

```mermaid
flowchart LR
    Investor(["User / Private PSE Investor"])
    Scheduler(["Windows Task Scheduler<br/>(Mon–Fri 4:00 PM PHT)"])
    Phisix(["Phisix / PSE Market Feed<br/>(Local :8080 / Public Fallback)"])

    subgraph Sys["Stock Market Decision Support System (stock-dss)"]
        UC1(("Fetch Live PSE<br/>Stock Data"))
        UC2(("Update RawData &<br/>History Sheets"))
        UC3(("Open Desktop<br/>Watchlist UI"))
        UC4(("Search, Filter, Sort<br/>& Export CSV"))
        UC5(("Add / Remove<br/>Watchlist Stocks"))
        UC6(("View Historical Trend<br/>Chart & Date Archive"))
        UC7(("Review Investor Valuation<br/>in Excel 'main' Tab"))
    end

    Scheduler --> UC1
    UC1 --> Phisix
    UC1 -. "<<include>>" .-> UC2

    Investor --> UC3
    Investor --> UC4
    Investor --> UC5
    Investor --> UC6
    Investor --> UC7
    UC3 -. "<<extend>> Manual Refresh" .-> UC1
    UC5 -. "<<include>>" .-> UC2
```

---

## 2. Entity-Relationship Diagram (ERD — Excel Data Model)

```mermaid
erDiagram
    RAW_DATA ||--o{ HISTORY : "tracks daily closes"
    RAW_DATA ||--|| MAIN_SUMMARY : "feeds formulas (read-only)"

    RAW_DATA {
        string Ticker_Symbol PK "Column C (e.g., URC, SECB)"
        date Date "Column A (PSE as_of YYYY-MM-DD)"
        string Company_Name "Column B"
        float Last_Traded_Price "Column D (PHP)"
        float Percent_Change "Column E (%)"
    }

    HISTORY {
        date Date PK "Column A (Composite PK)"
        string Ticker_Symbol PK,FK "Column C (Composite PK / FK)"
        string Company_Name "Column B"
        float Last_Traded_Price "Column D (PHP)"
        float Percent_Change "Column E (%)"
    }

    MAIN_SUMMARY {
        string Ticker "Formula =RawData!C_row"
        string Company_Name "Formula =RawData!B_row"
        float Latest_Close "Formula =RawData!D_row"
        float Daily_Change "Formula =RawData!E_row/100"
        int Logged_Days "Formula =COUNTIF(History!C, Ticker)"
        float Avg_Close "Formula =AVERAGEIF(History!C, Ticker, History!D)"
        float Vs_Average_Pct "Formula =(Latest-Avg)/Avg"
        string Trend_Status "Formula ABOVE AVG / BELOW AVG / AT AVG"
    }
```

---

## 3. Class & Module Structure Diagram (As-Built Python Architecture)

```mermaid
classDiagram
    class LauncherModule {
        +APP_PATH: str
        +UPDATER_PATH: str
        +find_browser() str
        +run_initial_sync() bool
        +wait_for_server(url) bool
        +main() void
    }

    class UpdaterModule {
        +LOCAL_API_URL: str
        +PUBLIC_PHISIX_URLS: list
        +LAST_SYNC_META: dict
        +fetch_live_quotes(tickers) tuple
        +fetch_pse_universe(force) tuple
        +update_workbook(file_path, backfill) bool
        +add_stock_to_workbook(file_path, symbol, name) tuple
        +remove_stock_from_workbook(file_path, symbol) tuple
    }

    class WatchlistHandler {
        +do_GET() void
        +do_POST() void
        -_send_json(code, obj) void
    }

    class AppServerModule {
        +FILE_PATH: str
        +LIVE_SYNC_INTERVAL_SECONDS: int
        +get_pse_market_status() dict
        +load_workbook_payload(force) dict
        +sync_market_data(backfill, wait) tuple
        +run_server(host, port) void
    }

    class ExcelWorkbook {
        +main: Worksheet
        +RawData: Worksheet
        +History: Worksheet
    }

    LauncherModule --> UpdaterModule : runs initial sync
    LauncherModule --> AppServerModule : starts localhost server
    AppServerModule --> WatchlistHandler : handles HTTP routes
    AppServerModule --> UpdaterModule : calls refresh & CRUD
    AppServerModule --> ExcelWorkbook : reads via pandas/openpyxl
    UpdaterModule --> ExcelWorkbook : writes RawData & History only
```

---

## 4. Activity Diagram (Daily Sync & Investor Decision Workflow)

```mermaid
flowchart TD
    Start((Start)) --> Trigger{"Trigger Source?"}
    Trigger -->|"Mon–Fri 4:00 PM<br/>Task Scheduler"| Fetch["Run updater.py<br/>Fetch PSE Quotes"]
    Trigger -->|"Investor launches<br/>launcher.py"| InitSync["Initial Sync + Start<br/>Local HTTP Server"]
    InitSync --> Fetch

    Fetch --> ApiCheck{"Local Phisix :8080<br/>reachable?"}
    ApiCheck -->|Yes| UseLocal["Parse Local JSON + as_of date"]
    ApiCheck -->|No| UsePub["Fallback: Public Phisix API<br/>or Direct PSE Quotes"]
    UseLocal --> LockCheck{"Is test_data.xlsx<br/>locked in Excel?"}
    UsePub --> LockCheck

    LockCheck -->|Yes| ErrLock["Catch PermissionError<br/>Log clear warning & stop write"]
    LockCheck -->|No| WriteXL["Backfill missed weekdays<br/>Write RawData & deduped History<br/>(Leave 'main' tab untouched)"]

    WriteXL --> OpenUI["Open Dark Desktop Watchlist UI<br/>(Edge/Chrome --app mode)"]
    ErrLock --> OpenUI

    OpenUI --> Action{"Investor Action"}
    Action -->|"Search / Filter / Sort"| OpenUI
    Action -->|"Add / Remove Stock"| CRUD["Validate symbol & update RawData<br/>(Preserve History)"] --> OpenUI
    Action -->|"Select Stock Row"| Chart["Display Interactive Trend Chart<br/>(5D MA, Zoom/Pan, Table, Archive)"]
    Chart --> Eval["Compare trend with Excel 'main'<br/>Valuation Sheet signals"]
    Eval --> Decide{"Meets Buy Criteria?"}
    Decide -->|No| OpenUI
    Decide -->|Yes| Broker["Proceed to external PSE broker<br/>(Outside system)"] --> Done((End))
```

---

## 5. Sequence Diagram (Scheduled Sync, Refresh & Watchlist CRUD)

```mermaid
sequenceDiagram
    actor Investor
    participant Sched as Windows Task Scheduler
    participant UI as Desktop UI (Edge --app)
    participant App as app.py (HTTP Server)
    participant Upd as updater.py
    participant Local as Local Phisix (:8080)
    participant Public as Public Phisix API
    participant XL as test_data.xlsx

    Note over Sched,XL: Flow 1 — Automated Weekday 4:00 PM Retrieval
    Sched->>Upd: Execute run_daily_update.bat (16:00 Mon–Fri)
    Upd->>Local: GET /stocks.json (timeout 2s)
    alt Local Phisix Online
        Local-->>Upd: 200 OK (stocks + as_of date)
    else Local Phisix Offline
        Upd->>Public: GET https://phisix-api3.appspot.com/stocks.json
        Public-->>Upd: 200 OK (stocks + as_of date)
    end
    Upd->>XL: Load RawData & History (openpyxl)
    alt Workbook Locked by Excel
        XL-->>Upd: PermissionError
        Upd-->>Sched: Log warning & abort safely
    else Workbook Writable
        Upd->>XL: Update RawData, backfill & upsert History (main untouched)
        XL-->>Upd: Saved successfully
    end

    Note over Investor,XL: Flow 2 — Investor Uses Desktop UI & Adds Stock
    Investor->>UI: Click "+ Add Stock" (e.g., SM)
    UI->>App: POST /api/watchlist/add {symbol: "SM"}
    App->>Upd: add_stock_to_workbook("SM")
    alt Invalid or Duplicate Symbol
        Upd-->>App: (False, validation message)
        App-->>UI: 400 Bad Request + Toast error
    else Valid New Ticker
        Upd->>XL: Append row to RawData + backfill 14d History
        Upd-->>App: (True, confirmation)
        App->>XL: Reload cached payload
        App-->>UI: 200 OK + Updated watchlist JSON
    end
```

---

## 6. System Architecture Diagram (Final v2)

```mermaid
flowchart LR
    subgraph UserPC["Windows Desktop Environment (Localhost Only)"]
        Sched["Windows Task Scheduler<br/>(Mon–Fri 4:00 PM)"]
        Browser["Edge / Chrome App Window<br/>(--app=http://127.0.0.1:PORT)"]
        Launcher["launcher.py<br/>(Process Orchestrator)"]
        Server["app.py<br/>(Python ThreadingHTTPServer<br/>+ Embedded Dark UI)"]
        Updater["updater.py<br/>(PSE Retriever & CRUD Engine)"]
        Excel[("test_data.xlsx<br/>• main (Valuation Formulas)<br/>• RawData (Live Snapshot)<br/>• History (Time Series)")]
        PhisixLocal["Local Java Phisix Server<br/>(Java 21 / Maven :8080)"]
    end

    subgraph External["External Fallback Feeds (HTTPS)"]
        PhisixPub["Public Phisix Mirror<br/>phisix-api3.appspot.com"]
        PSEDirect["PSE Security Frames<br/>frames.pse.com.ph"]
    end

    Sched -->|"Executes bat"| Updater
    Launcher -->|"1. Initial sync"| Updater
    Launcher -->|"2. Starts server"| Server
    Launcher -->|"3. Opens app window"| Browser
    Browser <-->|"HTTP JSON / HTML<br/>127.0.0.1"| Server
    Server -->|"Refresh & CRUD"| Updater
    Server -->|"Read (pandas)"| Excel
    Updater -->|"Write RawData/History<br/>(openpyxl)"| Excel
    Updater -->|"Tier 1: HTTP GET"| PhisixLocal
    Updater -.->|"Tier 2: HTTPS Fallback"| PhisixPub
    Updater -.->|"Tier 3: HTTPS Fallback"| PSEDirect
```

---

## 7. Data Flow Diagram — Context (Level 0) & Level 1 (NEW!)

### Level 0 — Context Diagram
```mermaid
flowchart LR
    Sched["Windows Task Scheduler<br/>(Mon–Fri 4:00 PM)"] -->|"Daily Schedule Trigger"| Sys(("0.0<br/>PSE Stock Market<br/>Decision Support<br/>System"))
    Phisix["Phisix / PSE Market Feed"] <-->|"Stock Quote Request /<br/>JSON Price & as_of Payload"| Sys
    Investor["User / Investor"] <-->|"Watchlist Queries, CRUD Inputs,<br/>Date Filters / Watchlist, Charts, CSV"| Sys
```

### Level 1 — Decomposed Data Flow Diagram
```mermaid
flowchart LR
    Sched["Task Scheduler"] -->|"4:00 PM Trigger"| P1(("1.0<br/>Fetch & Validate<br/>PSE Quotes"))
    Feed["Phisix / PSE Feed"] -->|"Raw JSON Quotes<br/>+ as_of Date"| P1
    P1 -->|"Validated Price<br/>& % Change Records"| P2(("2.0<br/>Persist & Backfill<br/>Excel Data"))

    D1[("D1: RawData Sheet")]
    D2[("D2: History Sheet")]
    D3[("D3: main Valuation Sheet")]

    P2 -->|"Daily Snapshot"| D1
    P2 -->|"Deduped History Rows"| D2
    D1 -.->|"Formula Read-Only Link"| D3

    Investor["User / Investor"] -->|"Add / Remove Ticker"| P3(("3.0<br/>Manage Watchlist<br/>CRUD"))
    P3 -->|"Validated Symbol"| P1
    P3 -->|"Insert / Delete Row"| D1
    P3 -->|"Backfill History"| D2

    D1 -->|"Current Watchlist"| P4(("4.0<br/>Render Dashboard,<br/>Trends & Export"))
    D2 -->|"Historical Series"| P4
    Investor -->|"Search, Sort, Date Filter,<br/>CSV Request"| P4
    P4 -->|"Watchlist View, Trend Chart,<br/>CSV File"| Investor
    D3 -->|"Buy/Hold/Sell Signals"| Investor
```

---

## 8. Emerging Technology / API Integration Diagram (NEW!)

```mermaid
flowchart LR
    Caller["updater.py<br/>fetch_live_quotes()"] -->|"Tier 1: GET /stocks.json<br/>timeout = 2s"| T1["Local Java Phisix<br/>http://localhost:8080"]
    T1 -->|"200 OK: stocks[] + as_of"| Parse["JSON Parser & Validator<br/>• Reject null prices<br/>• Extract YYYY-MM-DD as_of<br/>• Map symbol → price, %chg"]
    T1 -.->|"ConnectionError / Non-200"| T2["Tier 2: Public Phisix Mirrors<br/>https://phisix-api3.appspot.com<br/>timeout = 8s"]
    T2 -->|"200 OK: stocks[] + as_of"| Parse
    T2 -.->|"503 / Timeout"| T3["Tier 3: Direct PSE Frames<br/>https://frames.pse.com.ph/security/{sym}<br/>ThreadPoolExecutor, timeout = 5s"]
    T3 -->|"200 OK: regex quote"| Parse
    T3 -.->|"All Tiers Unreachable"| Fail["Record Sync Error in<br/>LAST_SYNC_META<br/>Keep Existing Excel Safe"]
    Parse -->|"Clean price_map + session_date"| Store["openpyxl Writer<br/>(RawData + History)"]
```

- **Why Phisix Microservice?** Replaced unstable `yfinance` PSE scraping with a lightweight RESTful Java/App Engine microservice (`phisix-org/phisix`) plus resilient public HTTPS fallbacks—requiring **zero paid API keys or stored credentials**.
- **Failure & Timeout Controls:** 2s fast-fail on localhost, 8s on public mirrors, 5s on direct PSE scraping, thread-safe sync lock (`_SYNC_LOCK`), and safe abort on Excel `PermissionError`.

---

## 9. UI Navigation / Screen Flow Diagram (Final v2)

```mermaid
flowchart LR
    Launch(["Launch via launcher.py<br/>or start_app.bat"]) --> Sync["Initial Background Sync<br/>(updater.py)"]
    Sync --> Main["Main Screen: PSE Market Updates<br/>• Live Status Pill (PSE OPEN/CLOSED)<br/>• Market Breadth (Up/Flat/Down)<br/>• Search, All/Gainers/Losers, Sort<br/>• Historical Date Picker<br/>• Watchlist Table"]

    Main -->|"Click Refresh"| Refresh["POST /api/refresh<br/>Toast Success / Error"] --> Main
    Main -->|"Click + Add Stock"| AddModal["Add Stock Modal<br/>Search 380+ PSE Tickers"] -->|"Select Ticker"| Main
    Main -->|"Click × Remove"| RemModal["Confirm Remove Modal<br/>(Preserves History)"] -->|"Confirm / Cancel"| Main
    Main -->|"Click Export CSV"| CSV["Download Filtered<br/>Watchlist CSV"] --> Main
    Main -->|"Click Stock Row / Chart"| Detail["Stock Detail View<br/>• High / Low / Avg / Return KPIs<br/>• Chart (7D/14D/30D/60D/ALL, 5D MA, Zoom/Pan)<br/>• Table Toggle"] -->|"← Watchlist"| Main
    Main -->|"Click Done / Close"| Exit(["Clean Shutdown<br/>Stop Local HTTP Server"])
```

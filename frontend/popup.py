import os
import re
import json
import random
import threading
import urllib.request
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import webview

try:
    import openpyxl
except ImportError:
    openpyxl = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
HTML_PATH = os.path.join(BASE_DIR, "index.html")
EXCEL_PATH = os.path.join(ROOT_DIR, "test_data.xlsx")

LOCAL_API_URL = "http://localhost:8080/stocks.json"
PSE_FRAMES_URL = "https://frames.pse.com.ph/security/{symbol}"
REFRESH_INTERVAL_SECONDS = 15

WATCHLIST_ORDER = [
    "ACR", "DNL", "EW", "FGEN", "MEG",
    "MONDE", "MRSGI", "SECB", "URC",
    "AUB", "BNCOM", "MWC", "FLI",
]

COMPANY_NAMES = {
    "ACR": "Alsons Consolidated Resources",
    "DNL": "D and L Industries DNL",
    "EW": "East West Banking Corporation",
    "FGEN": "First Gen Corporation",
    "MEG": "Megaworld",
    "MONDE": "Monde Nissin Corporation",
    "MRSGI": "Metro Retail Stores Group",
    "SECB": "Security Bank",
    "URC": "Universal Robina Corporation",
    "AUB": "Asia United Bank",
    "BNCOM": "Bank of Commerce",
    "MWC": "Manila Water Corporation",
    "FLI": "Filinvest Land",
}

FALLBACK_STOCKS = [
    {"symbol": "ACR", "name": "Alsons Consolidated Resources", "price": 0.84, "change": 15.07},
    {"symbol": "DNL", "name": "D and L Industries DNL", "price": 3.40, "change": -0.58},
    {"symbol": "EW", "name": "East West Banking Corporation", "price": 9.74, "change": 2.21},
    {"symbol": "FGEN", "name": "First Gen Corporation", "price": 19.70, "change": 0.51},
    {"symbol": "MEG", "name": "Megaworld", "price": 2.30, "change": -1.29},
    {"symbol": "MONDE", "name": "Monde Nissin Corporation", "price": 8.45, "change": 1.20},
    {"symbol": "MRSGI", "name": "Metro Retail Stores Group", "price": 1.32, "change": -0.75},
    {"symbol": "SECB", "name": "Security Bank", "price": 76.50, "change": 0.66},
    {"symbol": "URC", "name": "Universal Robina Corporation", "price": 88.20, "change": -0.90},
    {"symbol": "AUB", "name": "Asia United Bank", "price": 62.00, "change": 0.81},
    {"symbol": "BNCOM", "name": "Bank of Commerce", "price": 7.15, "change": 0.00},
    {"symbol": "MWC", "name": "Manila Water Corporation", "price": 26.80, "change": 1.52},
    {"symbol": "FLI", "name": "Filinvest Land", "price": 0.74, "change": -1.33},
]


def load_excel_history():
    history_map = {sym: [] for sym in WATCHLIST_ORDER}
    raw_latest = {}

    if openpyxl is None or not os.path.exists(EXCEL_PATH):
        return history_map, raw_latest

    try:
        wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
        if "History" in wb.sheetnames:
            sheet = wb["History"]
            for row in range(2, sheet.max_row + 1):
                dt_val = sheet.cell(row=row, column=1).value
                sym_val = sheet.cell(row=row, column=3).value
                price_val = sheet.cell(row=row, column=4).value
                chg_val = sheet.cell(row=row, column=5).value
                if dt_val and sym_val and price_val is not None:
                    sym = str(sym_val).strip()
                    if sym in history_map:
                        dt_str = dt_val.strftime("%Y-%m-%d") if hasattr(dt_val, "strftime") else str(dt_val).strip()
                        val = float(price_val)
                        history_map[sym].append({
                            "date": dt_str,
                            "close": round(val, 3 if val < 5 else 2),
                            "change": round(float(chg_val or 0.0), 2),
                        })

        if "RawData" in wb.sheetnames:
            raw_sheet = wb["RawData"]
            for row in range(2, raw_sheet.max_row + 1):
                sym_val = raw_sheet.cell(row=row, column=3).value
                price_val = raw_sheet.cell(row=row, column=4).value
                chg_val = raw_sheet.cell(row=row, column=5).value
                if sym_val and price_val is not None:
                    sym = str(sym_val).strip()
                    val = float(price_val)
                    raw_latest[sym] = {
                        "price": round(val, 3 if val < 5 else 2),
                        "change": round(float(chg_val or 0.0), 2),
                    }
    except Exception:
        pass

    return history_map, raw_latest


def fetch_pse_direct_quote(symbol):
    """Fetches live quote directly from PSE's public security page (frames.pse.com.ph)."""
    url = PSE_FRAMES_URL.format(symbol=symbol.lower())
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Cache-Control": "no-cache",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            if resp.status == 200:
                html = resp.read().decode("utf-8", errors="ignore")
                price_match = re.search(
                    r'(?:Last\s*Traded\s*Price|last-price|quote-price)[^>]*>\s*([0-9,]+\.\d+)',
                    html,
                    re.IGNORECASE,
                )
                chg_match = re.search(r'([+-]?\d+\.\d+)\s*%', html)
                if price_match:
                    raw_p = float(price_match.group(1).replace(",", ""))
                    price = round(raw_p, 3 if raw_p < 5 else 2)
                    change = round(float(chg_match.group(1)), 2) if chg_match else 0.0
                    return symbol, {"price": price, "change": change}
    except Exception:
        pass
    return symbol, None


def build_history_series(symbol, latest_price, latest_change, real_rows=None, days=90):
    real_rows = real_rows or []
    decimals = 3 if latest_price < 5 else 2

    if len(real_rows) >= 2:
        series = list(real_rows[-days:])
        today_str = datetime.now().strftime("%Y-%m-%d")
        if series[-1]["date"] == today_str:
            series[-1]["close"] = round(latest_price, decimals)
            series[-1]["change"] = round(latest_change, 2)
        else:
            series.append({
                "date": today_str,
                "close": round(latest_price, decimals),
                "change": round(latest_change, 2),
            })
        return series[-days:]

    rng = random.Random(sum(ord(c) for c in symbol))
    raw_prices = [float(latest_price)]

    prev_factor = 1 + (latest_change / 100.0)
    prev_price = latest_price / prev_factor if prev_factor != 0 else latest_price
    raw_prices.append(prev_price)

    for _ in range(days - 2):
        step_pct = rng.uniform(-0.032, 0.032)
        prev_price = max(0.05, prev_price / (1 + step_pct))
        raw_prices.append(prev_price)

    raw_prices.reverse()
    dates = []
    cursor = datetime.now()
    while len(dates) < days:
        if cursor.weekday() < 5:
            dates.append(cursor.strftime("%Y-%m-%d"))
        cursor -= timedelta(days=1)
    dates.reverse()

    history = []
    for i, p in enumerate(raw_prices):
        rounded_p = round(p, decimals)
        if i == 0:
            chg = round(rng.uniform(-1.5, 1.5), 2)
        elif i == len(raw_prices) - 1:
            chg = round(latest_change, 2)
        else:
            prev = round(raw_prices[i - 1], decimals)
            chg = round(((rounded_p - prev) / prev) * 100, 2) if prev else 0.0
        history.append({"date": dates[i], "close": rounded_p, "change": chg})

    return history


class DesktopAPI:
    def get_stocks(self):
        local_map = {}
        source_mode = "FALLBACK"

        # 1. Check leader's Java backend first if running on localhost:8080
        try:
            req = urllib.request.Request(LOCAL_API_URL, headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=1.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    for s in data.get("stocks", []):
                        sym = s.get("symbol")
                        price = s.get("price", {}).get("amount")
                        pct = s.get("percentChange")
                        if sym and price is not None:
                            val = float(price)
                            local_map[sym] = {
                                "price": round(val, 3 if val < 5 else 2),
                                "change": round(float(pct or 0.0), 2),
                            }
                    if local_map:
                        source_mode = "LIVE API"
        except Exception:
            pass

        # 2. Fetch live quotes directly from PSE (frames.pse.com.ph) if localhost:8080 is off
        if not local_map:
            with ThreadPoolExecutor(max_workers=13) as executor:
                results = list(executor.map(fetch_pse_direct_quote, WATCHLIST_ORDER))
            pse_map = {sym: quote for sym, quote in results if quote is not None}
            if pse_map:
                local_map = pse_map
                source_mode = "LIVE PSE"

        excel_history, excel_raw = load_excel_history()
        if not local_map and excel_raw:
            local_map = excel_raw
            source_mode = "EXCEL DATA"

        fallback_lookup = {item["symbol"]: item for item in FALLBACK_STOCKS}
        enriched = []

        for sym in WATCHLIST_ORDER:
            name = COMPANY_NAMES.get(sym, sym)
            if sym in local_map:
                price = local_map[sym]["price"]
                change = local_map[sym]["change"]
            else:
                price = fallback_lookup[sym]["price"]
                change = fallback_lookup[sym]["change"]

            history = build_history_series(sym, price, change, real_rows=excel_history.get(sym))
            enriched.append({
                "symbol": sym,
                "name": name,
                "price": price,
                "change": change,
                "history": history,
            })

        now_str = datetime.now().strftime("%I:%M:%S %p")
        status_label = f"{source_mode} · {now_str}"
        return {"status": status_label, "stocks": enriched}

    def close_window(self):
        if webview.windows:
            webview.windows[0].destroy()


def live_refresh_loop(window, api, stop_event):
    while not stop_event.wait(REFRESH_INTERVAL_SECONDS):
        try:
            fresh_data = api.get_stocks()
            payload = json.dumps(fresh_data)
            window.evaluate_js(f"if (window.applyLiveUpdate) window.applyLiveUpdate({payload});")
        except Exception:
            break


def build_final_html(api):
    with open(HTML_PATH, "r", encoding="utf-8") as f:
        html = f.read()

    css_path = os.path.join(BASE_DIR, "style.css")
    js_path = os.path.join(BASE_DIR, "script.js")

    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()
    with open(js_path, "r", encoding="utf-8") as f:
        js = f.read()

    stock_data = api.get_stocks()
    payload = json.dumps(stock_data)
    bootstrap = f"""
    <style>{css}</style>
    <script>
      window.__INITIAL_STOCKS__ = {payload};
    </script>
    """
    html = html.replace('<link rel="stylesheet" href="style.css" />', bootstrap)
    html = html.replace('<script src="script.js"></script>', f"<script>{js}</script>")
    html = html.replace(
        '<span id="status-badge" class="badge">UPDATED</span>',
        f'<span id="status-badge" class="badge">{stock_data["status"]}</span>',
    )
    return html


if __name__ == "__main__":
    api = DesktopAPI()
    final_html = build_final_html(api)
    stop_event = threading.Event()

    window = webview.create_window(
        title="PSE Stock Updates — Watchlist",
        html=final_html,
        js_api=api,
        width=900,
        height=690,
        resizable=False,
        frameless=True,
        easy_drag=True,
    )

    def start_background_sync():
        t = threading.Thread(target=live_refresh_loop, args=(window, api, stop_event), daemon=True)
        t.start()

    window.events.closed += stop_event.set
    webview.start(start_background_sync)
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import MagicMock, patch

import openpyxl
import requests

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_DIR not in sys.path:
    sys.path.insert(0, REPO_DIR)

import app as dss_app
import updater


def _create_sample_workbook(path: str):
    """Creates a clean isolated test workbook with formula-protected 'main', 'RawData', and 'History' tabs."""
    wb = openpyxl.Workbook()
    main = wb.active
    main.title = "main"
    main["A1"] = "Ticker"
    main["B1"] = "Latest Price"
    main["C1"] = "Signal"
    main["A2"] = "=RawData!C2"
    main["B2"] = "=RawData!D2"
    main["C2"] = '=IF(B2<=60,"BUY ZONE","HOLD")'

    raw = wb.create_sheet("RawData")
    raw.append(["Date", "Company Name", "Ticker Symbol", "Last Traded Price", "Percent Change"])
    raw.append(["2026-12-28", "Universal Robina Corporation", "URC", 60.00, 0.50])
    raw.append(["2026-12-28", "Delisted Test Corp", "DELIST", 1.25, 0.00])

    hist = wb.create_sheet("History")
    hist.append(["Date", "Company Name", "Ticker Symbol", "Last Traded Price", "Percent Change"])
    hist.append(["2026-12-28", "Universal Robina Corporation", "URC", 60.00, 0.50])

    wb.save(path)


class TestStockDSS(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="stock_dss_test_")
        self.xlsx_path = os.path.join(self.tmp_dir, "test_data.xlsx")
        _create_sample_workbook(self.xlsx_path)
        updater._record_sync_meta(source=None, error=None, as_of_date=None)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    # TC-01 / FR-01: Parse Phisix payload, extract real trading date, ignore null-price entries
    def test_tc01_parse_phisix_payload_and_as_of_date(self):
        payload = {
            "as_of": "2026-12-29T15:00:00+08:00",
            "stocks": [
                {"symbol": "URC", "name": "Universal Robina", "price": {"amount": 60.8}, "percentChange": -1.02},
                {"symbol": "BROKEN", "name": "Null Price Co", "price": {"amount": None}, "percentChange": 0.0},
            ],
        }
        parsed = updater._parse_phisix_stocks(payload)
        self.assertIn("URC", parsed)
        self.assertNotIn("BROKEN", parsed)
        self.assertAlmostEqual(parsed["URC"]["price"], 60.8)
        self.assertEqual(updater._extract_as_of_date(payload), "2026-12-29")

    # TC-02 / FR-02 & NFR-02: Graceful fallback from offline local Phisix to public Phisix API
    def test_tc02_fallback_local_to_public_phisix(self):
        mock_ok = MagicMock()
        mock_ok.status_code = 200
        mock_ok.json.return_value = {
            "as_of": "2026-12-29T15:00:00+08:00",
            "stocks": [{"symbol": "URC", "name": "Universal Robina", "price": {"amount": 61.2}, "percentChange": 1.5}],
        }

        def fake_get(url, timeout=5, **kwargs):
            if "localhost:8080" in url:
                raise requests.exceptions.ConnectionError("Local Phisix offline")
            return mock_ok

        with patch("updater.requests.get", side_effect=fake_get):
            quotes, hist_base, source = updater.fetch_live_quotes(tickers=["URC"])

        self.assertEqual(source, "Public Phisix")
        self.assertIn("URC", quotes)
        self.assertEqual(updater.get_last_sync_meta()["asOfDate"], "2026-12-29")
        self.assertEqual(hist_base, updater.PUBLIC_PHISIX_HISTORY_BASE)

    # TC-03 / FR-03 & FR-04: Prevent duplicate same-day History rows and preserve delisted ticker gracefully
    def test_tc03_update_no_duplicates_and_skip_delisted(self):
        fake_quotes = {"URC": {"name": "Universal Robina Corporation", "price": 61.50, "change": 2.50}}
        updater._record_sync_meta(as_of_date="2026-12-29")

        with patch("updater.fetch_live_quotes", return_value=(fake_quotes, None, "Local Phisix")):
            ok1 = updater.update_workbook(self.xlsx_path, backfill=False)
            ok2 = updater.update_workbook(self.xlsx_path, backfill=False)

        self.assertTrue(ok1)
        self.assertTrue(ok2)

        wb = openpyxl.load_workbook(self.xlsx_path, data_only=False)
        raw = wb["RawData"]
        hist = wb["History"]

        # URC updated to 2026-12-29; DELIST untouched (no null overwrite)
        self.assertEqual(raw["A2"].value, "2026-12-29")
        self.assertAlmostEqual(raw["D2"].value, 61.50)
        self.assertAlmostEqual(raw["D3"].value, 1.25)

        # History has exactly one row for (2026-12-29, URC)
        urc_dec29 = [
            r for r in range(2, hist.max_row + 1)
            if str(hist.cell(r, 1).value).startswith("2026-12-29") and hist.cell(r, 3).value == "URC"
        ]
        self.assertEqual(len(urc_dec29), 1)

    # TC-04 / FR-05 (Definition of Done): Investor formulas on 'main' tab remain untouched after writes
    def test_tc04_main_tab_formulas_preserved(self):
        fake_quotes = {
            "URC": {"name": "Universal Robina Corporation", "price": 59.00, "change": -1.67},
            "SM": {"name": "SM Investments Corporation", "price": 850.00, "change": 0.80},
        }
        updater._record_sync_meta(as_of_date="2026-12-29")

        with patch("updater.fetch_live_quotes", return_value=(fake_quotes, None, "Local Phisix")):
            self.assertTrue(updater.update_workbook(self.xlsx_path, backfill=False))
            ok_add, _ = updater.add_stock_to_workbook(self.xlsx_path, "SM", "SM Investments Corporation", backfill_days=0)
            self.assertTrue(ok_add)

        wb = openpyxl.load_workbook(self.xlsx_path, data_only=False)
        main = wb["main"]
        self.assertEqual(main["A2"].value, "=RawData!C2")
        self.assertEqual(main["B2"].value, "=RawData!D2")
        self.assertEqual(main["C2"].value, '=IF(B2<=60,"BUY ZONE","HOLD")')

    # TC-05 / FR-06 & NFR-02: Locked Excel file PermissionError handled safely without crashing
    def test_tc05_locked_workbook_permission_error(self):
        with patch("updater.openpyxl.load_workbook", side_effect=PermissionError("File locked by Excel")):
            ok = updater.update_workbook(self.xlsx_path, backfill=False)
        self.assertFalse(ok)
        self.assertIn("Close test_data.xlsx", updater.get_last_sync_meta()["error"])

    # TC-06 / FR-07: Add Stock rejects invalid symbols and duplicates
    def test_tc06_add_stock_validation_and_duplicate_rejection(self):
        ok_bad, msg_bad = updater.add_stock_to_workbook(self.xlsx_path, "BAD$SYM!", "", backfill_days=0)
        self.assertFalse(ok_bad)
        self.assertIn("valid PSE ticker", msg_bad)

        ok_empty, _ = updater.add_stock_to_workbook(self.xlsx_path, "   ", "", backfill_days=0)
        self.assertFalse(ok_empty)

        ok_dup, msg_dup = updater.add_stock_to_workbook(self.xlsx_path, "urc", "", backfill_days=0)
        self.assertFalse(ok_dup)
        self.assertIn("already on your watchlist", msg_dup)

    # TC-07 / FR-08: Remove Stock deletes from RawData while preserving History rows
    def test_tc07_remove_stock_preserves_history(self):
        ok, msg = updater.remove_stock_from_workbook(self.xlsx_path, "URC")
        self.assertTrue(ok)
        self.assertIn("History preserved", msg)

        wb = openpyxl.load_workbook(self.xlsx_path)
        raw_tickers = [wb["RawData"].cell(r, 3).value for r in range(2, wb["RawData"].max_row + 1)]
        hist_tickers = [wb["History"].cell(r, 3).value for r in range(2, wb["History"].max_row + 1)]
        self.assertNotIn("URC", raw_tickers)
        self.assertIn("URC", hist_tickers)

    # TC-08 / FR-09, FR-10 & NFR-01: Local UI server endpoints and load latency (< 1.0s)
    def test_tc08_app_payload_and_http_endpoints_performance(self):
        orig_path = dss_app.FILE_PATH
        try:
            dss_app.FILE_PATH = self.xlsx_path
            t0 = time.perf_counter()
            payload = dss_app.load_workbook_payload(force=True)
            elapsed = time.perf_counter() - t0

            self.assertEqual(payload["status"], "UPDATED")
            self.assertEqual(len(payload["stocks"]), 2)
            self.assertLess(elapsed, 1.0, f"Payload load too slow: {elapsed:.3f}s")

            server = ThreadingHTTPServer(("127.0.0.1", 0), dss_app.WatchlistHandler)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as r:
                    self.assertEqual(r.status, 200)
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/stocks", timeout=3) as r:
                    data = json.loads(r.read().decode("utf-8"))
                    self.assertEqual(data["status"], "UPDATED")
                    self.assertEqual(data["stocks"][0]["symbol"], "URC")
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3) as r:
                    html = r.read().decode("utf-8")
                    self.assertIn("PSE Market Updates", html)
            finally:
                server.shutdown()
                server.server_close()
        finally:
            dss_app.FILE_PATH = orig_path


if __name__ == "__main__":
    unittest.main(verbosity=2)

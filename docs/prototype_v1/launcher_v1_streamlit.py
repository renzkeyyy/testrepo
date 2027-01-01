import os
import sys
import time
import socket
import shutil
import tempfile
import subprocess
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_PATH = os.path.join(BASE_DIR, "app.py")


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def find_browser():
    """Find Microsoft Edge or Google Chrome on Windows."""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            r"Google\Chrome\Application\chrome.exe",
        ),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return shutil.which("msedge") or shutil.which("chrome")


def wait_for_server(url, timeout=20):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{url}/_stcore/health", timeout=1) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def kill_process_tree(proc):
    if proc and proc.poll() is None:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            proc.terminate()


def main():
    browser_path = find_browser()
    if not browser_path:
        print("Error: Could not find Microsoft Edge or Google Chrome.")
        return

    port = get_free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"[1/3] Starting Streamlit on {url} ...")

    streamlit_proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            APP_PATH,
            f"--server.port={port}",
            "--server.headless=true",
            "--browser.gatherUsageStats=false",
        ],
        cwd=BASE_DIR,
    )

    if not wait_for_server(url):
        kill_process_tree(streamlit_proc)
        print("Error: Streamlit server did not respond in time.")
        return

    # Fresh profile directory per launch prevents Edge from exiting early
    profile_dir = tempfile.mkdtemp(prefix="watchlist_popup_")
    print(f"[2/3] Launching pop-up window via {os.path.basename(browser_path)} ...")

    browser_proc = subprocess.Popen(
        [
            browser_path,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=840,690",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
        ]
    )

    print("[3/3] Pop-up running. Close the window or click 'Got it' to exit.")

    try:
        while True:
            if streamlit_proc.poll() is not None:
                print("Streamlit exited ('Got it' clicked). Closing pop-up...")
                break
            if browser_proc.poll() is not None:
                print("Pop-up window closed. Stopping Streamlit...")
                break
            time.sleep(0.25)
    finally:
        kill_process_tree(browser_proc)
        kill_process_tree(streamlit_proc)
        shutil.rmtree(profile_dir, ignore_errors=True)
        print("Shutdown complete.")


if __name__ == "__main__":
    main()
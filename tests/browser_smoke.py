"""Optional local smoke test. Requires playwright and a Chromium executable."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, OPSDESK_DB=str(Path(tmp) / "smoke.db"))
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1", "--port", "8767"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen("http://127.0.0.1:8767/health", timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        else:
            raise RuntimeError("Local server did not start")
        with sync_playwright() as p:
            launch_args = {"headless": True, "args": ["--no-sandbox"]}
            if os.getenv("CHROMIUM_PATH"):
                launch_args["executable_path"] = os.environ["CHROMIUM_PATH"]
            browser = p.chromium.launch(**launch_args)
            page = browser.new_page(viewport={"width": 1200, "height": 800})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto("http://127.0.0.1:8767")
            page.locator("#title").fill("Menu sync")
            page.locator("#description").fill("menu not syncing to delivery app")
            page.get_by_role("button", name="Suggest category with local model").click()
            page.wait_for_function("document.querySelector('#suggestion').textContent.includes('Suggested: delivery')")
            page.locator("#category").select_option("delivery")
            page.get_by_role("button", name="Create ticket").click()
            page.wait_for_function("document.querySelector('#openCount').textContent === '1'")
            page.get_by_role("button", name="Resolve ticket").click()
            page.wait_for_function("document.querySelector('#resolvedCount').textContent === '1'")
            page.locator("#filter").select_option("open")
            page.wait_for_function("document.querySelector('#tickets').textContent.includes('No tickets')")
            page.locator("#filter").select_option("all")
            page.get_by_role("button", name="Reopen ticket").click()
            page.wait_for_function("document.querySelector('#openCount').textContent === '1'")
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors, errors
            browser.close()
        print("Browser smoke test passed: classification, creation, resolution, filtering, reopening, mobile width, no page errors.")
    finally:
        server.terminate()
        server.wait(timeout=10)

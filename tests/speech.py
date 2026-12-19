"""Independent Chrome audio probe. Run tests/audio.ps1 first."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--port",
            "8125",
            "--log-level",
            "warning",
        ],
        env=dict(
            os.environ,
            DATABASE_PATH=tmp + "/audio.sqlite",
            GROQ_API_KEY="",
            SECURE_COOKIE="0",
        ),
    )
    try:
        time.sleep(4)
        with sync_playwright() as pw:
            cookies = []
            for name in ["question", "issue", "location", "confirm"]:
                path = Path("data/.cache/" + name + ".wav").resolve()
                assert path.is_file()
                browser = pw.chromium.launch(
                    channel="chrome",
                    args=[
                        "--use-fake-device-for-media-stream",
                        "--use-fake-ui-for-media-stream",
                        "--use-file-for-fake-audio-capture=" + str(path) + "%noloop",
                    ],
                )
                context = browser.new_context()
                context.add_cookies(cookies)
                page = context.new_page()
                page.add_init_script("localStorage.offline='true'")
                page.goto("http://127.0.0.1:8125")
                page.wait_for_selector('.online:text("Online")')
                cookies = context.cookies()
                page.locator(".mic").click()
                page.wait_for_timeout(5700)
                page.locator(".mic").click()
                try:
                    page.wait_for_selector(
                        "article:not(.user),[role=alert]", timeout=15000
                    )
                except Exception:
                    pass
                page.wait_for_timeout(500)
                print(
                    name,
                    ascii(
                        page.locator("article,.state,[role=alert]").all_inner_texts()
                    ),
                    flush=True,
                )
                if name == "question":
                    assert (
                        page.locator(".source").first.get_attribute("href")
                        == "https://iiitp.ac.in/contact"
                    )
                if name == "issue":
                    assert "room number" in page.locator("article").last.inner_text()
                if name == "location":
                    assert page.get_by_text("Confirm", exact=True).is_visible()
                if name == "confirm":
                    page.get_by_text("My Requests", exact=True).first.click()
                    page.wait_for_selector("summary", timeout=4000)
                    print(page.locator("summary").inner_text())
                browser.close()
    finally:
        proc.terminate()
        proc.wait()

"""Run from repository root after npm run build."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests
from playwright.sync_api import expect, sync_playwright

base = "http://127.0.0.1:8124"
with tempfile.TemporaryDirectory() as tmp:
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--port",
            "8124",
            "--log-level",
            "warning",
        ],
        env=dict(
            os.environ,
            DATABASE_PATH=tmp + "/test.sqlite",
            GROQ_API_KEY="",
            ADMIN_SECRET="browser",
            SECURE_COOKIE="0",
        ),
    )
    try:
        for _ in range(70):
            try:
                if requests.get(base + "/api/health").ok:
                    break
            except requests.ConnectionError:
                time.sleep(0.25)
        with sync_playwright() as pw:
            wav = Path("data/.cache/question.wav").resolve()
            args = [
                "--use-fake-device-for-media-stream",
                "--use-fake-ui-for-media-stream",
            ]
            if wav.exists():
                args.append("--use-file-for-fake-audio-capture=" + str(wav) + "%noloop")
            browser = pw.chromium.launch(channel="chrome", args=args)
            page = browser.new_page(viewport=dict(width=1440, height=900))
            page.set_default_timeout(7000)
            errors = []
            page.on("pageerror", lambda e: print(e.stack) or errors.append(str(e)))
            page.goto(base)
            page.wait_for_selector('.online:text("Online")')
            page.screenshot(path="docs/assistant.png")
            page.set_viewport_size(dict(width=390, height=844))
            page.screenshot(path="docs/mobile.png")
            assert page.evaluate("document.body.scrollWidth<=390")
            page.set_viewport_size(dict(width=1440, height=900))
            if wav.exists():
                page.locator(".mic").click()
                try:
                    page.wait_for_selector("article,[role=alert]", timeout=10000)
                except Exception:
                    pass
                print(
                    "Chrome recognition:",
                    page.locator(".state,article,[role=alert]").all_inner_texts(),
                )
            page.add_init_script("""window.SpeechRecognition=class {
              start(){this.onstart();this.onresult({results:[[{transcript:window.words}]]});this.onend()}
              abort(){}
            }
            window.spoken=[]
            let originalSpeak=speechSynthesis.speak.bind(speechSynthesis)
            speechSynthesis.speak=u=>{spoken.push(u.text);u.addEventListener('start',()=>window.started=true);originalSpeak(u)}""")
            page.reload()
            page.get_by_title("Clear conversation").click()
            expect(page.locator(".state")).to_have_text("Ready")

            def say(text):
                page.evaluate("(x)=>window.words=x", text)
                count = page.locator("article").count()
                page.locator(".mic").click()
                expect(page.locator("article")).to_have_count(count + 2)

            say("What B.Tech programmes does IIIT Pune offer?")
            expect(page.locator(".source")).to_have_attribute(
                "href", "https://iiitp.ac.in/academics/ug-pg-schemes"
            )
            page.wait_for_timeout(800)
            print("Synthesis started:", page.evaluate("!!window.started"))
            say("What about the fees?")
            expect(page.locator("article").last).to_contain_text("academic year")
            say("My hostel fan is not working")
            say("Hostel B room 204")
            say("yes")
            tid = page.locator("summary").inner_text().split("CD-")[1][:10]
            assert tid in page.evaluate("spoken.at(-1)")
            page.reload()
            page.get_by_text("My Requests", exact=True).first.click()
            page.get_by_text("CD-" + tid, exact=False).first.click()
            page.screenshot(path="docs/requests.png")
            page.get_by_text("Admin Dashboard", exact=True).first.click()
            page.locator("[type=password]").fill("browser")
            page.get_by_text("Unlock").click()
            expect(page.locator("summary")).to_contain_text(tid)
            page.get_by_text("Knowledge Base", exact=True).first.click()
            page.wait_for_selector(".metrics b")
            page.screenshot(path="docs/knowledge.png")
            assert not errors, errors
            print(
                "PASS injected transcripts, speech calls, source, persistence, admin, knowledge"
            )
            browser.close()
    finally:
        proc.terminate()
        proc.wait()

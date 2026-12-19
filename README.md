# CampusDesk AI

**Your campus. One conversation away.** An independent Comsync internship demonstration using IIIT Pune public information. No affiliation, administrative integration or email delivery.

A resident with a broken fan needs a way to report it and check progress. An applicant needs the right programme or fee document among many dated notices. CampusDesk puts both tasks in one conversation while keeping public evidence separate from private prototype tickets.

![Assistant in Chrome](docs/assistant.png)

[Mobile](docs/mobile.png) · [My Requests](docs/requests.png) · [Knowledge Base](docs/knowledge.png) · [Submission](SUBMISSION.md) · [Demo script](DEMO.md)

## Run locally

Use Python 3.13, Node 20.19+ and Chrome. The repository includes an official-source snapshot. No crawl or provider key is required for local mode. From the project root in PowerShell on a fresh checkout run

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.venv/Scripts/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [CampusDesk](http://127.0.0.1:8000) or [API docs](http://127.0.0.1:8000/docs). For frontend hot reload run `npm.cmd --prefix frontend run dev` in a second shell. The Vite proxy targets port 8000. Rebuild after changes and restart FastAPI after the first build or any data or configuration change. Linux users can substitute `.venv/bin/python` and `npm`.

### Configuration

Use the ignored root `.env` or process environment. Keep secrets server-side.

| Variable | Behaviour |
| --- | --- |
| GROQ_API_KEY | Enables Groq native tool calls. Empty selects deterministic local workflows and BM25 excerpts. |
| GROQ_MODEL | Default llama-3.3-70b-versatile. Choose a tool-capable model available to your account. |
| ADMIN_SECRET | A long random secret unlocks Admin Dashboard. Blank disables it. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. |
| DATABASE_PATH | Defaults to campus.sqlite. Use a writable persistent path. |
| SECURE_COOKIE | Set 1 behind HTTPS. Use 0 on localhost. |
| VOSK_PATH | Optional unpacked English model folder. Defaults to data/.cache/vosk-model-small-en-us-0.15. |

### Voice

Allow the microphone on localhost or HTTPS. Tap once per turn. Browser recognition ends on silence or a second tap. Auto uses the browser locale to pick Indian English or Hindi. Select Hindi explicitly for Devanagari. Voice availability depends on the OS and browser. Interrupt replies with the microphone or Stop speaking. The composer works without audio.

**Recommended for this Windows demonstration** — in Settings enable local English recognition, then tap the microphone to start and again to finish. Audio goes to this FastAPI instance for transcription and is discarded. It takes up to 29 seconds per clip. For a fresh installation add the optional model first and restart FastAPI.

```powershell
.venv/Scripts/python -m pip install vosk==0.3.45
New-Item -Type Directory -Force data/.cache
curl.exe -fL https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o data/.cache/english.zip
Expand-Archive data/.cache/english.zip -DestinationPath data/.cache
```

Browser recognition can send audio to the browser vendor. Groq mode sends conversation text and selected evidence to Groq. Use demonstration details only. Check the transcript before confirming. Say “change location” to correct a complaint or “no” to abandon it.

## Architecture

```mermaid
flowchart TD
  A[React, Vite, Tailwind and Lucide] --> B[Web Speech or optional local Vosk]
  B --> C[FastAPI chat]
  A -->|Text| C
  C --> D[Groq tool calls or local routing]
  D --> E[Pydantic validation]
  E --> F[BM25 and source excerpts]
  E --> G[Propose action]
  G -->|Explicit confirmation| H[SQLite tickets and history]
  I[Official pages and PDFs] --> J[Requests, Playwright, BeautifulSoup and PyMuPDF]
  J --> F
  F --> K[Transcript, citation cards and speech synthesis]
  H --> K
  A -->|Session cookie or admin secret| H
```

The prompt and tool schemas live in `backend/agent/orchestrator.py` and `backend/database.py`. The agent can search, find contacts, draft mail, propose complaints or document requests, list, track and cancel. Only validated arguments are used. A short history and pending proposal live in SQLite. Explicit confirmation runs the saved operation inside a transaction. An exact normalized active duplicate returns its existing ID. Tickets are scoped to a 30-day HTTP-only browser cookie. Losing the cookie loses access. Reset clears chat state and preserves tickets. Admin uses a bearer secret. Routing labels are illustrative.

Knowledge answers use server-selected links and extracts. Groq can select a verbatim passage from untrusted evidence. Invalid selections fall back to an excerpt. Local mode includes targeted extraction for curriculum headings, contact details and the JoSAA/CSAB annual figure. Fee follow-ups ask for the applicable year. Always consult the underlying dated document for complete tables and eligibility.

## Refresh official information

Install Chrome and run from the root

```powershell
.venv/Scripts/python backend/rag/crawler.py 145
```

The argument caps unique attempted URLs. Back up the snapshot before refreshing. The crawler checks robots rules, reads sitemaps and links, confines downloads to the three approved hosts, delays requests, renders thin HTML with headless Chrome and extracts PDF text without OCR. A 24-hour cache lives in data/.cache. Each run replaces data/sources.json and data/report.json. Restart the server to index 480-word windows with 75-word overlap. BM25 combines normalized terms, title matches and a small year boost. The Knowledge Base shows searchable totals. The report also lists failures and PDF discoveries. Discovery does not imply extraction. No scheduled refresh.

## Try it

* Ask “What B.Tech programmes does IIIT Pune offer?” then “What about the fees?” and “2026 general”. Open the source.
* Say “My hostel fan is not working”, “North Hall room five”, then “yes please”. Ask “What is my complaint status?” and compare the ID with My Requests.
* Try “Create a bonafide certificate request”, supply a demonstration name and purpose and confirm. Open the ticket to draft an email. Use “cancel my ticket” with an ID if several exist.
* Try “Mere hostel room ka fan kaam nahi kar raha hai” or “बीटेक कोर्स”. Local language handling is partial. Official passages remain in their original language.

## Verification

```powershell
.venv/Scripts/python -m pytest -q
npm.cmd --prefix frontend run build
.venv/Scripts/python tests/browser.py
# Optional Windows audio integration test after Vosk setup
./tests/audio.ps1
.venv/Scripts/python tests/speech.py
```

Browser tests start temporary isolated servers on ports 8124 and 8125 and require installed Chrome. The first checks UI flows with injected transcripts and saves screenshots. It also probes native recognition if the sample exists. The second uses generated audio through Chrome's virtual microphone, real recording, Vosk, local routing, SQLite and speech synthesis. Neither proves human usability or live Groq access.

## Deploy

Build with `docker build -t campusdesk .` and run with `docker run --rm -p 8000:8000 -v campus-data:/storage campusdesk`. The image uses browser voice and the saved index. Refresh outside the image. On Render or a similar Docker host, connect the repository, choose Docker, mount persistent writable storage at /storage, set DATABASE_PATH=/storage/campus.sqlite, SECURE_COOKIE=1, ADMIN_SECRET and optional Groq variables. Use a single instance, HTTPS and health path /api/health. Verify a test ticket survives a restart. SQLite needs a persistent volume. Do not put real records into this demonstration.

## Limits and next steps

The crawler has bounded coverage. Scans, interactive tabs, counters and flattened tables need review. BM25 can retrieve a related passage that does not fully answer a question. Names and room numbers are recognition risks. Local mode covers common phrases and simple context. Add multilingual evaluation, OCR, hybrid ranking and live provider tests next. Before an institutional pilot add identity integration, retention and deletion controls, rate limits, managed backups and approved department workflows.

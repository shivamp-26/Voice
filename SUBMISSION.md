# CampusDesk AI · Comsync FDE submission

Students should be able to move from a question to a traceable outcome without finding the right office or learning a form. IIIT Pune has dated PDFs, programme pages and administrative notices, making it a useful test of both evidence quality and workflow reliability.

## Delivered

The React app combines browser speech, optional local English audio recognition, cited search, ticket management, source browsing, a protected admin view and settings. FastAPI validates tool arguments and stores proposals, requests and status events in SQLite. Confirmation writes a real prototype ticket. An administrator can update its status and the same browser can retrieve it later. Drafts can be copied or opened in a mail client. No institutional request or email is sent.

Groq integration uses native function calls with a separate evidence-selection step. The model cannot supply citation URLs or commit an action directly. Local mode remains useful without credentials. It uses rules and extractive search and has a narrower language range.

## Evidence and gaps

The December 19, 2026 run attempted 145 URLs. It extracted 126 unique documents. The searchable index contains **92 HTML pages, 33 PDFs and 386 chunks** across iiitp.ac.in and placement.iiitp.ac.in. There were 182 discovered PDF URLs. Nine duplicates, two redirects and eight empty or unreadable documents were skipped. The placement homepage was excluded separately because animated counters were captured at zero. The placement statistics, recruiter and contact pages remain indexed.

The [crawl report](data/report.json) lists individual failures, including the 2026–27 calendar file named Calender, a late fees notice and holiday lists. Other calendar documents are searchable. Coverage includes curriculum, admission, research, administration, contacts, activities, placement and notices. It does not cover every semester tab, scan or linked announcement.

## Verification on Windows

| Check | Result |
| --- | --- |
| Python 3.13 pytest | 11 passed, one Starlette TestClient deprecation warning |
| Vite production build | Passed, 1,576 modules transformed |
| Headless Chrome with injected transcripts | Passed source link, fee clarification, complaint, reload, admin visibility, knowledge view, mobile width and speech start |
| Native Web Speech recognition with generated audio | Unreliable. Incorrect transcript in one run and timeout on the final probe. |
| Chrome virtual microphone with Vosk | Actual audio for a contact query, broken fan, North Hall room five and yes please. Contact citation displayed, synthesis entered Speaking, CD-B207E182AC appeared in chat and My Requests in the temporary database. |
| Groq | Tool parsing and timeout fallback tested with simulated provider responses. No live API key. |
| Local server | Root, health and coverage endpoints verified. No public deployment, Docker runtime or remote repository available. |

An earlier audio test misrecognized “Hostel B room two hundred four”. We added a location correction step before confirmation. Other fixes included a React chat scroll crash, atomic snapshot writes and exclusion of uninitialized counters. Synthesis events verify browser playback started. Human listening and physical microphone quality remain unverified.

## Trade-offs

SQLite and a single server simplify demonstration. Browser sessions lack cross-device recovery. BM25 is fast and inspectable, but weaker on paraphrases. The model can select exact evidence while source context and complex tables still need review. The spoken answer is shortened. Hindi support depends on installed voices and recognition. No independent feedback has been collected.

Next priorities are a supervised student trial, numerical accuracy checks across admission categories, live Groq evaluation, multilingual retrieval and institutional authentication before handling real records.

[Setup and architecture](README.md) · [Four-minute demo and independent test](DEMO.md) · [Local app](http://127.0.0.1:8000)

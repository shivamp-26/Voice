import json
import os
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

router = APIRouter()
path = Path(os.getenv("VOSK_PATH", "data/.cache/vosk-model-small-en-us-0.15"))
model = None
lock = Lock()
try:
    import vosk

    enabled = (path / "am/final.mdl").is_file()
except (ImportError, OSError):
    enabled = False


def recognize(raw):
    global model
    with lock:
        if model is None:
            vosk.SetLogLevel(-1)
            model = vosk.Model(str(path))
        recognizer = vosk.KaldiRecognizer(model, 16000)
        recognizer.AcceptWaveform(bytes(raw))
        return json.loads(recognizer.FinalResult())["text"]


@router.post("/api/transcribe")
async def transcribe(request: Request):
    if not enabled:
        raise HTTPException(503, "English model unavailable")
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Expected mono 16 kHz PCM")
    audio = bytearray()
    async for chunk in request.stream():
        if len(audio) + len(chunk) > 1000000:
            raise HTTPException(413, "Maximum 30 seconds")
        audio.extend(chunk)
    if not audio or len(audio) % 2:
        raise HTTPException(422, "Invalid audio")
    return {"text": await run_in_threadpool(recognize, audio)}

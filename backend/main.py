import hashlib
import json
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles

from backend import database as d
from backend import speech
from backend.agent import orchestrator as agent
from backend.rag import retrieval as rag

app = FastAPI()
app.include_router(speech.router)


@app.middleware("http")
async def private(request, call_next):
    if (
        request.method != "GET"
        and request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return Response(status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def owner(request: Request, response: Response):
    token = request.cookies.get("campus")
    if not token or len(token) != 64:
        token = secrets.token_hex(32)
        response.set_cookie(
            "campus",
            token,
            httponly=True,
            samesite="strict",
            secure=os.getenv("SECURE_COOKIE") == "1",
            max_age=2592000,
        )
    return hashlib.sha256(token.encode()).hexdigest()


def admin(request: Request):
    secret = os.getenv("ADMIN_SECRET")
    if not secret or not secrets.compare_digest(
        request.headers.get("authorization", "").encode(), ("Bearer " + secret).encode()
    ):
        raise HTTPException(403, "Admin secret missing or incorrect.")


@app.get("/api/health")
def health(user=Depends(owner)):
    return dict(
        ok=True,
        offline=speech.enabled,
        mode="Groq" if os.getenv("GROQ_API_KEY") else "Local",
    )


@app.get("/api/knowledge/stats")
def stats():
    return rag.stats()


@app.get("/api/knowledge/sources")
def sources():
    return rag.sources


@app.get("/api/requests")
def requests(user=Depends(owner)):
    with d.db() as c:
        return d.list_requests(c, user)


@app.get("/api/requests/{ticket_id}")
def detail(ticket_id: d.ID, user=Depends(owner)):
    with d.db() as c:
        return d.track_request(c, user, ticket_id)


@app.post("/api/requests")
def submit(body: d.Submit, response: Response, user=Depends(owner)):
    with d.db() as c:
        item, new = d.create_request(c, user, body.details)
        response.status_code = 201 if new else 200
        return item


@app.post("/api/requests/{ticket_id}/cancel")
def cancel(ticket_id: d.ID, body: d.Confirm, user=Depends(owner)):
    with d.db() as c:
        return d.cancel_request(c, user, ticket_id)


@app.get("/api/admin/requests", dependencies=[Depends(admin)])
def all_items():
    with d.db() as c:
        return d.list_requests(c, None)


@app.patch("/api/admin/requests/{ticket_id}/status", dependencies=[Depends(admin)])
def update(ticket_id: d.ID, body: d.Change):
    with d.db() as c:
        return d.transition(c, d.track_request(c, None, ticket_id), body.status)


@app.delete("/api/chat")
def reset(user=Depends(owner)):
    with d.db() as c:
        c.execute("delete from chats where owner=?", (user,))
    return {}


@app.post("/api/chat")
def chat(body: agent.Message, user=Depends(owner)):
    with d.db() as c:
        row = c.execute("select body from chats where owner=?", (user,)).fetchone()
    state = json.loads(row[0]) if row else {}
    result = agent.reply(body, state, user)
    with d.db() as c:
        current = c.execute("select body from chats where owner=?", (user,)).fetchone()
        if current != row:
            raise HTTPException(409, "Conversation changed. Please retry.")
        if "execute" in result:
            result = agent.execute(c, user, *result["execute"])
        state["history"] = (state.get("history", []) + [body.message, result["text"]])[
            -8:
        ]
        c.execute("insert or replace into chats values(?,?)", (user, json.dumps(state)))
    return result


dist = Path(__file__).resolve().parents[1] / "frontend/dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))

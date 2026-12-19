import json

import pymupdf
import pytest
import requests
from fastapi.testclient import TestClient

from backend.main import app, rag
from backend.rag.crawler import extract, normalize, pdf


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("ADMIN_SECRET", "test")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    return TestClient(app)


def ask(c, text):
    r = c.post("/api/chat", json={"message": text})
    assert r.status_code == 200, r.text
    return r.json()


def test_extract():
    title, body, links = extract(
        "<nav>Hide</nav><main><h1>Fees</h1><table><tr><td>Fee</td><td>123</td></tr></table></main>"
    )
    assert title == "Fees" and "Fee | 123" in body and "Hide" not in body


def test_normalize():
    assert normalize("/abc/#extra") == normalize("https://iiitp.ac.in/abc")
    assert normalize("/a b") == normalize("/a%20b")
    assert not normalize("https://iiitp.ac.in.fake.com")
    assert not normalize("/login")


def test_pdf():
    with pymupdf.open() as doc:
        doc.new_page().insert_text((40, 50), "Academic calendar")
        assert "Academic calendar" in pdf(doc.tobytes())


def test_search(client):
    a = ask(client, "What B.Tech programmes does IIIT Pune offer?")
    assert "Computer Science" in a["text"]
    assert a["sources"][0]["url"] == "https://iiitp.ac.in/academics/ug-pg-schemes"
    assert "B.Tech" in ask(client, "what about the fees?")["text"]
    assert "2026" in ask(client, "2026 general")["text"]
    assert "iiitp.ac.in" in ask(client, "contact")["text"]
    assert not ask(client, "zyzzxyz")["sources"]


def test_actions(client):
    ask(client, "Mere hostel room ka fan kaam nahi kar raha hai.")
    assert ask(client, "Hostel B, room 204.")["pending"]["category"] == "Electrical"
    assert not client.get("/api/requests").json()
    item = ask(client, "Yes.")["tickets"][0]
    path = "/api/requests/" + item["id"]
    assert client.get(path).json() == item
    assert item["id"] in ask(client, "status of my complaint")["text"]
    stranger = TestClient(app)
    assert stranger.get(path).status_code == 404
    assert stranger.post(path + "/cancel", json={"confirmed": True}).status_code == 404
    assert client.post(path + "/cancel", json={"confirmed": False}).status_code == 422
    assert ask(client, "cancel my ticket")["pending"]
    assert ask(client, "हाँ")["tickets"][0]["status"] == "Cancelled"
    assert len(client.get(path).json()["history"]) == 2


def test_duplicate_admin(client):
    args = dict(
        category="Transcript", description="degree", student_details="A Student"
    )
    assert client.post("/api/requests", json={"details": args}).status_code == 422

    def submit():
        return client.post("/api/requests", json=dict(details=args, confirmed=True))

    r = submit()
    assert r.status_code == 201 and submit().json() == r.json()
    path = "/api/admin/requests"
    assert client.get(path).status_code == 403
    path += "/" + r.json()["id"] + "/status"
    for status in ("In Progress", "Resolved"):
        assert (
            client.patch(
                path, headers={"Authorization": "Bearer test"}, json={"status": status}
            ).json()["status"]
            == status
        )
    assert client.get("/api/requests").json()[0]["status"] == "Resolved"


def test_model_failure(client, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")

    def timeout(*a, **kw):
        raise requests.Timeout()

    monkeypatch.setattr(requests, "post", timeout)
    assert ask(client, "contact")["notice"]
    monkeypatch.setattr(rag, "index", None)
    assert "verify" in ask(client, "programmes")["text"]


def test_native_call(client, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    args = {"category": "Electrical", "location": "B 204", "description": "Broken fan"}

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": dict(
                                        name="create_complaint",
                                        arguments=json.dumps(args),
                                    )
                                }
                            ]
                        }
                    }
                ]
            }

    monkeypatch.setattr(requests, "post", lambda *a, **kw: Response())
    assert ask(client, "Broken fan B 204")["pending"] == args
    assert not client.get("/api/requests").json()
    ask(client, "no")
    args["category"] = "Invalid"
    assert ask(client, "contact")["notice"]
    assert not client.get("/api/requests").json()


def test_email(client):
    assert "Dear" in ask(client, "draft email for transcript")["draft"]
    assert client.get("/api/requests/bad").status_code == 422
    assert client.get("/api/knowledge/stats").json()["chunks"] > 0


def test_correction(client):
    assert "room number" in ask(client, "My hostel fan is not working")["text"]
    ask(client, "B room five")
    ask(client, "Change location")
    assert (
        ask(client, "North Hall room five")["pending"]["location"]
        == "North Hall room five"
    )
    assert ask(client, "yes")["tickets"][0]["location"] == "North Hall room five"


def test_isolation_and_reset(client):
    ask(client, "Create a bonafide certificate request")
    ask(client, "Demo student for scholarship")
    client.delete("/api/chat")
    assert "tickets" not in ask(client, "yes")
    assert client.get("/api/requests").json() == []

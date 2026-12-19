import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

Category = Literal[
    "Bonafide",
    "Transcript",
    "Academic",
    "Hostel",
    "Electrical",
    "Plumbing",
    "Wi-Fi",
    "Mess",
    "Library",
    "Infrastructure",
    "Grievance",
]
departments = dict(
    zip(
        Category.__args__,
        ["Academic Office"] * 3
        + [
            "Hostel Office",
            "Maintenance",
            "Maintenance",
            "IT Support",
            "Mess Committee",
            "Library",
            "Maintenance",
            "Student Affairs",
        ],
    )
)
Text = Annotated[str, Field(min_length=2, max_length=800)]
ID = Annotated[str, Field(pattern=r"^CD-[A-F0-9]{10}$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Create(Input):
    category: Category
    description: Text
    student_details: Text


class Complaint(Input):
    category: Category
    description: Text
    location: Text


class Ticket(Input):
    ticket_id: ID


class Change(Input):
    status: Literal["In Progress", "Resolved", "Cancelled"]


class Confirm(Input):
    confirmed: Literal[True]


class Submit(Confirm):
    details: Create | Complaint


@contextmanager
def db():
    con = sqlite3.connect(os.getenv("DATABASE_PATH", "campus.sqlite"), timeout=8)
    try:
        con.execute(
            "create table if not exists tickets(id text primary key,owner text,body text)"
        )
        con.execute(
            "create table if not exists chats(owner text primary key,body text)"
        )
        con.execute("begin immediate")
        yield con
        con.commit()
    finally:
        con.close()


def list_requests(con, owner):
    rows = con.execute(
        "select body from tickets where owner=? or ? is null order by rowid desc",
        (owner, owner),
    )
    return [json.loads(row[0]) for row in rows]


def track_request(con, owner, ticket_id):
    row = con.execute(
        "select body from tickets where id=? and (owner=? or ? is null)",
        (ticket_id, owner, owner),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Ticket not found in this session.")
    return json.loads(row[0])


def transition(con, item, status):
    if item.get("status") in ("Resolved", "Cancelled", status):
        raise HTTPException(409, "This status change is unavailable.")
    item["status"] = status
    item["updated"] = datetime.now(timezone.utc).isoformat()
    item.setdefault("created", item["updated"])
    item.setdefault("history", []).append(dict(status=status, date=item["updated"]))
    con.execute("update tickets set body=? where id=?", (json.dumps(item), item["id"]))
    return item


def create_request(con, owner, args):
    fields = args.model_dump()
    for old in list_requests(con, owner):
        if old["status"] in ("Pending", "In Progress") and all(
            old.get(k, "").casefold() == v.casefold() for k, v in fields.items()
        ):
            return old, False
    key = "CD-" + secrets.token_hex(5).upper()
    con.execute("insert into tickets values(?,?,?)", (key, owner, "{}"))
    return transition(
        con, dict(id=key, department=departments[args.category], **fields), "Pending"
    ), True


def create_complaint(con, owner, args):
    return create_request(con, owner, args)


def cancel_request(con, owner, ticket_id):
    return transition(con, track_request(con, owner, ticket_id), "Cancelled")

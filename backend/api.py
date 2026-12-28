import sqlite3
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, HttpUrl, StringConstraints, field_validator

from .repositories.db import connection
from .services.introductions import introduction

router = APIRouter()
DB = Annotated[sqlite3.Connection, Depends(connection)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class Inquiry(BaseModel):
    service: Literal["supplier", "buyer", "manufacturer", "importer", "forwarder"] | None = None
    product: Text
    country: Text
    criteria: Text


def web_url(value):
    url = HttpUrl(value)
    if url.username or url.password:
        raise ValueError("Credentials not allowed")
    return url


class Candidate(BaseModel):
    name: Text
    domain: Text

    @field_validator("domain")
    @classmethod
    def normalize(cls, value):
        url = web_url(value if "://" in value else "https://" + value)
        host = url.host.removeprefix("www.").removesuffix(".")
        if "." not in host:
            raise ValueError("Invalid domain")
        return host


class Evidence(BaseModel):
    url: Text
    checked_at: Text
    finding: Text

    @field_validator("url")
    @classmethod
    def validate_url(cls, value):
        return str(web_url(value))

    @field_validator("checked_at")
    @classmethod
    def validate_date(cls, value):
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError("Expected YYYY-MM-DD")
        return value


class Assessment(BaseModel):
    verdict: Literal["추천", "보류", "제외"]
    reason: Text


class Consent(BaseModel):
    party: Literal["client", "candidate"]
    scope: Text
    status: Literal["approved", "revoked"]


def required(db, sql, key):
    row = db.execute(sql, (key,)).fetchone()
    if row is None:
        raise HTTPException(404, "대상이 없습니다.")
    return dict(row)


def candidate(db, key):
    return required(db, "SELECT id FROM candidates WHERE id=?", key)


def history(db, key):
    return [dict(r) for r in db.execute(
        "SELECT * FROM consents WHERE candidate_id=? ORDER BY id DESC", (key,))]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/requests")
def inquiries(db: DB):
    return [dict(r) for r in db.execute("SELECT * FROM requests ORDER BY id DESC")]


@router.post("/requests", status_code=201)
def create_inquiry(body: Inquiry, db: DB):
    result = db.execute("INSERT INTO requests(product,country,criteria,service) VALUES(?,?,?,?)",
                        (body.product, body.country, body.criteria, body.service))
    return {"id": result.lastrowid}


@router.get("/requests/{key}")
def inquiry(key: int, db: DB):
    return required(db, "SELECT * FROM requests WHERE id=?", key)


@router.post("/requests/{key}/candidates", status_code=201)
def create_candidate(key: int, body: Candidate, db: DB):
    inquiry(key, db)
    result = db.execute(
        "INSERT INTO candidates(request_id,name,domain) VALUES(?,?,?) "
        "ON CONFLICT(request_id,domain) DO NOTHING", (key, body.name, body.domain))
    if not result.rowcount:
        raise HTTPException(409, "이미 등록된 도메인입니다.")
    return {"id": result.lastrowid}


@router.get("/requests/{key}/comparison")
def comparison(key: int, db: DB):
    inquiry(key, db)
    rows = db.execute("SELECT c.*,a.verdict,a.reason FROM candidates c "
                      "LEFT JOIN assessments a ON c.id=a.candidate_id WHERE request_id=?", (key,))
    result = []
    for row in rows:
        item = dict(row)
        item["evidence"] = [dict(r) for r in db.execute(
            "SELECT * FROM evidence WHERE candidate_id=? ORDER BY id DESC", (row["id"],))]
        item["history"] = history(db, row["id"])
        item["introduction"] = introduction(item["history"], "contact")
        result.append(item)
    return result


@router.post("/candidates/{key}/evidence", status_code=201)
def evidence(key: int, body: Evidence, db: DB):
    candidate(db, key)
    result = db.execute("INSERT INTO evidence(candidate_id,url,checked_at,finding) VALUES(?,?,?,?)",
                        (key, body.url, body.checked_at, body.finding))
    return {"id": result.lastrowid}


@router.put("/candidates/{key}/assessment")
def assess(key: int, body: Assessment, db: DB):
    candidate(db, key)
    db.execute("INSERT INTO assessments(candidate_id,verdict,reason) VALUES(?,?,?) "
               "ON CONFLICT(candidate_id) DO UPDATE SET verdict=excluded.verdict,reason=excluded.reason",
               (key, body.verdict, body.reason))
    return body


@router.post("/candidates/{key}/consents", status_code=201)
def consent(key: int, body: Consent, db: DB):
    candidate(db, key)
    result = db.execute("INSERT INTO consents(candidate_id,party,scope,status) VALUES(?,?,?,?)",
                        (key, body.party, body.scope, body.status))
    return {"id": result.lastrowid}


@router.get("/candidates/{key}/introduction-status")
def status(key: int, db: DB, scope: Text = "contact"):
    candidate(db, key)
    return introduction(history(db, key), scope)

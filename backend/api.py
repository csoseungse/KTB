import sqlite3
import json
import os
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from .services import discovery, operations, reports
from .services.maps import Location, map_links
from pydantic import BaseModel, HttpUrl, StringConstraints, field_validator

from .repositories.db import connection
from .services.introductions import introduction
from .auth import User, require_admin

router = APIRouter()
DB = Annotated[sqlite3.Connection, Depends(connection)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class Inquiry(BaseModel):
    notify_email: str = ""
    service: Literal["supplier", "buyer", "manufacturer", "importer", "forwarder"] | None = None
    product: Text
    country: Text
    criteria: Text

    @field_validator("notify_email")
    @classmethod
    def email(cls, value):
        if value and not operations.valid_email(value):
            raise ValueError("Invalid address")
        return value


def web_url(value):
    url = HttpUrl(value)
    if url.username or url.password:
        raise ValueError("Credentials not allowed")
    return url


class Candidate(Location):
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
    verified: bool = False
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


def admin_candidate(db, key, user, edit=False):
    if edit:
        db.execute("BEGIN IMMEDIATE")
    row = required(db, "SELECT request_id FROM candidates WHERE id=?", key)
    record = inquiry(row["request_id"], db, user)
    require_admin(user)
    if edit and record["stage"] == "ready":
        raise HTTPException(409, "수정 전 조사 중으로 변경하세요.")


def history(db, key):
    return [dict(r) for r in db.execute(
        "SELECT * FROM consents WHERE candidate_id=? ORDER BY id DESC", (key,))]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/mail-available")
def mail_available(user: User):
    return {"enabled":operations.mail_enabled()}


@router.get("/requests")
def inquiries(db: DB, user: User):
    if user["role"] == "admin":
        rows = db.execute("SELECT r.*,u.username AS customer FROM requests r "
                          "LEFT JOIN users u ON r.owner_id=u.id ORDER BY r.id DESC")
    else:
        rows = db.execute("SELECT * FROM requests WHERE owner_id=? ORDER BY id DESC", (user["id"],))
    return [dict(r) for r in rows]


@router.post("/requests", status_code=201)
def create_inquiry(body: Inquiry, db: DB, user: User):
    if body.notify_email and not operations.mail_enabled():
        raise HTTPException(409, "메일 알림이 비활성 상태입니다.")
    result = db.execute("INSERT INTO requests(product,country,criteria,service,owner_id,notify_email) VALUES(?,?,?,?,?,?)",
                        (body.product, body.country, body.criteria, body.service, user["id"],body.notify_email or None))
    operations.enqueue(db,result.lastrowid,"received",os.getenv("KTB_ADMIN_EMAIL"))
    return {"id": result.lastrowid}


@router.get("/requests/{key}")
def inquiry(key: int, db: DB, user: User):
    row = required(db, "SELECT * FROM requests WHERE id=?", key)
    if user["role"] != "admin" and row["owner_id"] != user["id"]:
        raise HTTPException(404, "대상이 없습니다.")
    return row


class Progress(BaseModel):
    stage: Literal["received", "researching", "ready"]


@router.put("/requests/{key}/stage")
def change_stage(key: int, body: Progress, db: DB, user: User):
    db.execute("BEGIN IMMEDIATE")
    record = inquiry(key, db, user)
    require_admin(user)
    if body.stage == "ready":
        rows = comparison(key, db, user)
        if any(c["analysis"] and not c["reviewed_by"] for c in rows):
            raise HTTPException(409, "AI 후보의 출처를 확인하고 평가를 저장하세요.")
        pages = {lang: reports.report(record,rows,lang) for lang in ("ko","en")}
        db.execute("INSERT OR REPLACE INTO reports(request_id,body) VALUES(?,?)",
                   (key,json.dumps(pages,ensure_ascii=False)))
        if record["stage"] != "ready":
            operations.enqueue(db,key,"ready",record["notify_email"])
    else:
        db.execute("DELETE FROM reports WHERE request_id=?",(key,))
        db.execute("DELETE FROM notifications WHERE request_id=? AND event='ready' AND sent_at IS NULL",(key,))
    db.execute("UPDATE requests SET stage=? WHERE id=?", (body.stage, key))
    return body


@router.post("/requests/{key}/candidates", status_code=201)
def create_candidate(key: int, body: Candidate, db: DB, user: User):
    db.execute("BEGIN IMMEDIATE")
    record = inquiry(key, db, user)
    require_admin(user)
    if record["stage"]=="ready":
        raise HTTPException(409, "수정 전 조사 중으로 변경하세요.")
    result = db.execute(
        "INSERT INTO candidates(request_id,name,domain,address,map_embed) VALUES(?,?,?,?,?) "
        "ON CONFLICT(request_id,domain) DO NOTHING", (key, body.name, body.domain, body.address, body.map_embed))
    if not result.rowcount:
        raise HTTPException(409, "이미 등록된 도메인입니다.")
    return {"id": result.lastrowid}


@router.put("/candidates/{key}/location")
def update_location(key: int, body: Location, db: DB, user: User):
    admin_candidate(db,key,user,edit=True)
    db.execute("UPDATE candidates SET address=?,map_embed=? WHERE id=?",
               (body.address,body.map_embed,key))
    return {"ok": True}


@router.get("/requests/{key}/comparison")
def comparison(key: int, db: DB, user: User):
    record = inquiry(key, db, user)
    if user["role"] != "admin" and record["stage"] != "ready":
        return []
    rows = db.execute("SELECT c.*,a.verdict,a.reason FROM candidates c "
                      "LEFT JOIN assessments a ON c.id=a.candidate_id WHERE request_id=?", (key,))
    result = []
    for row in rows:
        item = dict(row)
        item["maps"] = map_links(item)
        if item["analysis"]:
            item["analysis"]=json.loads(item["analysis"])
        item["evidence"] = [dict(r) for r in db.execute(
            "SELECT * FROM evidence WHERE candidate_id=? ORDER BY id DESC", (row["id"],))]
        item["history"] = history(db, row["id"])
        item["introduction"] = introduction(item["history"], "contact")
        if user["role"] != "admin":
            item["history"] = []
            item.pop("reviewed_by")
        result.append(item)
    return result


@router.post("/candidates/{key}/evidence", status_code=201)
def evidence(key: int, body: Evidence, db: DB, user: User):
    admin_candidate(db, key, user, edit=True)
    db.execute("UPDATE candidates SET reviewed_by=NULL,reviewed_at=NULL WHERE id=?", (key,))
    result = db.execute("INSERT INTO evidence(candidate_id,url,checked_at,finding) VALUES(?,?,?,?)",
                        (key, body.url, body.checked_at, body.finding))
    return {"id": result.lastrowid}


@router.put("/candidates/{key}/assessment")
def assess(key: int, body: Assessment, db: DB, user: User):
    admin_candidate(db, key, user, edit=True)
    if not body.verified and db.execute("SELECT analysis FROM candidates WHERE id=?",(key,)).fetchone()[0]:
        raise HTTPException(409, "AI 후보의 출처를 확인하고 평가를 저장하세요.")
    db.execute("UPDATE candidates SET reviewed_by=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",(user["id"],key))
    db.execute("INSERT INTO assessments(candidate_id,verdict,reason) VALUES(?,?,?) "
               "ON CONFLICT(candidate_id) DO UPDATE SET verdict=excluded.verdict,reason=excluded.reason",
               (key, body.verdict, body.reason))
    return body


@router.post("/candidates/{key}/consents", status_code=201)
def consent(key: int, body: Consent, db: DB, user: User):
    admin_candidate(db, key, user)
    result = db.execute("INSERT INTO consents(candidate_id,party,scope,status) VALUES(?,?,?,?)",
                        (key, body.party, body.scope, body.status))
    return {"id": result.lastrowid}


@router.get("/candidates/{key}/introduction-status")
def status(key: int, db: DB, user: User, scope: Text = "contact"):
    admin_candidate(db, key, user)
    return introduction(history(db, key), scope)


@router.get("/operations")
def operations_status(db: DB, user: User):
    require_admin(user)
    return operations.monitor(db)


@router.get("/requests/{key}/report")
def read_report(key: int, db: DB, user: User, language: Literal["ko","en"]="ko"):
    record = inquiry(key,db,user)
    if record["stage"] != "ready":
        raise HTTPException(404,"대상이 없습니다.")
    row = db.execute("SELECT body FROM reports WHERE request_id=?",(key,)).fetchone()
    if row:
        return HTMLResponse(json.loads(row["body"])[language])
    return HTMLResponse(reports.report(record,comparison(key,db,user),language))


class Search(BaseModel):
    language: Literal["ko","en"]="ko"
    confirmed: Literal[True]


@router.post("/requests/{key}/discover")
def discover(key: int, body: Search, db: DB, user: User):
    require_admin(user)
    record=inquiry(key,db,user)
    if record["stage"]=="ready":
        raise HTTPException(409, "수정 전 조사 중으로 변경하세요.")
    try:
        leads=discovery.discover(record,body.language)
    except HTTPException as exc:
        if exc.status_code==502:
            operations.event(db,"ai","error")
            db.commit()
        raise
    db.execute("BEGIN IMMEDIATE")
    if inquiry(key,db,user)["stage"]=="ready":
        raise HTTPException(409,"수정 전 조사 중으로 변경하세요.")
    count=0
    for lead in leads:
        result=db.execute("INSERT INTO candidates(request_id,name,domain,analysis) VALUES(?,?,?,?) "
                          "ON CONFLICT(request_id,domain) DO NOTHING",
                          (key,lead["name"],lead["domain"],json.dumps(lead["analysis"],ensure_ascii=False)))
        if result.rowcount:
            count+=1
            db.executemany("INSERT INTO evidence(candidate_id,url,checked_at,finding) VALUES(?,?,?,?)",
                           [(result.lastrowid,url,date.today().isoformat(),title) for url,title in lead["sources"]])
    if count:
        db.execute("UPDATE requests SET stage='researching' WHERE id=?",(key,))
    operations.event(db,"ai","ok" if leads else "no_matches")
    return {"added":count,"duplicates":len(leads)-count}

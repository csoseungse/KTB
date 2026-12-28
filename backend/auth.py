import hashlib
import secrets
import sqlite3
import time
from collections import deque
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .repositories.db import connection

router = APIRouter(prefix="/api/auth")
DB = Annotated[sqlite3.Connection, Depends(connection)]
COOKIE = "ktb_session"
LIFETIME = 8 * 3600
_attempts = deque()
_lock = Lock()


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.@-]+$")
    password: str = Field(min_length=12, max_length=128, repr=False)

    @field_validator("username")
    @classmethod
    def normalize(cls, value):
        return value.lower()


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=3, dklen=32, maxmem=64*1024**2)


def add_user(db, credentials, role="customer"):
    salt = secrets.token_bytes(16)
    return db.execute(
        "INSERT INTO users(username,salt,password_hash,role) VALUES(?,?,?,?)",
        (credentials.username, salt, password_hash(credentials.password, salt), role)
    ).lastrowid


def throttle():
    # This service accepts one local host only. Limit expensive hashes per process.
    with _lock:
        now = time.monotonic()
        while _attempts and _attempts[0] <= now - 60:
            _attempts.popleft()
        if len(_attempts) >= 20:
            raise HTTPException(429, "잠시 후 다시 시도하세요.")
        _attempts.append(now)


def digest(token):
    return hashlib.sha256(token.encode()).digest()


def current_user(request: Request, db: DB):
    row = db.execute(
        "SELECT u.id,u.username,u.role FROM sessions s JOIN users u ON u.id=s.user_id "
        "WHERE s.digest=? AND s.expires>?",
        (digest(request.cookies.get(COOKIE, "")), int(time.time()))
    ).fetchone()
    if not row:
        raise HTTPException(401, "로그인이 필요합니다.")
    return dict(row)


User = Annotated[dict, Depends(current_user)]


def require_admin(user):
    if user["role"] != "admin":
        raise HTTPException(403, "접근 제한")


@router.get("/me")
def me(user: User):
    return user


def start_session(db, request, response, uid):
    now = int(time.time())
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE digest=? OR expires<=?",
               (digest(request.cookies.get(COOKIE, "")), now))
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (digest(token), uid, now+LIFETIME))
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=LIFETIME,
                        secure=request.url.scheme == "https")
    return {"ok": True}


@router.post("/register", status_code=201)
def register(body: Credentials, db: DB, request: Request, response: Response):
    throttle()
    try:
        uid = add_user(db, body)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "사용할 수 없는 아이디입니다.")
    return start_session(db, request, response, uid)


@router.post("/login")
def login(body: Credentials, db: DB, request: Request, response: Response):
    throttle()
    row = db.execute("SELECT * FROM users WHERE username=?", (body.username,)).fetchone()
    candidate = password_hash(body.password, row["salt"] if row else bytes(16))
    if not row or not secrets.compare_digest(candidate, row["password_hash"]):
        raise HTTPException(401, "아이디 또는 비밀번호를 확인하세요.")
    return start_session(db, request, response, row["id"])


@router.post("/logout")
def logout(request: Request, response: Response, db: DB):
    db.execute("DELETE FROM sessions WHERE digest=?", (digest(request.cookies.get(COOKIE, "")),))
    response.delete_cookie(COOKIE, httponly=True, samesite="strict")
    return {"ok": True}

import asyncio
import logging
import os
import re
import smtplib
import sqlite3
import ssl
import time
from contextlib import closing
from datetime import datetime, timezone
from email.message import EmailMessage
from threading import Lock

WORKER = Lock()
LOG = logging.getLogger("ktb.operations")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def valid_email(value):
    return bool(value and len(value)<=254 and re.fullmatch(
        r"[a-zA-Z0-9_.+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}",value))


def mail_enabled():
    return (os.getenv("KTB_MAIL_ENABLED")=="1" and bool(os.getenv("SMTP_HOST"))
            and valid_email(os.getenv("SMTP_FROM")))


def event(db, name, result):
    db.execute("INSERT OR REPLACE INTO operations VALUES(?,?,?)", (name,result,now()))


def enqueue(db, key, kind, recipient):
    if mail_enabled() and valid_email(recipient):
        db.execute("INSERT INTO notifications(request_id,event,recipient) VALUES(?,?,?)",
                   (key,kind,recipient))


def send(row):
    message=EmailMessage()
    message["From"]=os.environ["SMTP_FROM"]
    message["To"]=row["recipient"]
    message["Subject"]="KTB · "+{"received":"New request / 신규 의뢰",
                                 "ready":"Report ready / 보고서 완료"}[row["event"]]
    message.set_content("KTB · #"+str(row["request_id"])+"\n"
                        "KTB에서 로그인 후 확인하세요.\nSign in to KTB to view this update.")
    with smtplib.SMTP(os.environ["SMTP_HOST"],int(os.getenv("SMTP_PORT","587")),timeout=12) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.getenv("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)


def deliver(db):
    if not mail_enabled():
        return
    rows=db.execute("SELECT * FROM notifications WHERE sent_at IS NULL AND attempts<5 "
                    "AND next_try<=? ORDER BY id LIMIT 5",(int(time.time()),)).fetchall()
    for row in rows:
        try:
            send(row)
        except Exception as exc:
            with db:
                db.execute("UPDATE notifications SET attempts=attempts+1,last_error=?,next_try=? WHERE id=?",
                           (type(exc).__name__,int(time.time())+60*2**row["attempts"],row["id"]))
                event(db,"mail","error")
        else:
            with db:
                db.execute("UPDATE notifications SET sent_at=?,last_error=NULL WHERE id=?",(now(),row["id"]))
                event(db,"mail","ok")


def snapshot(db, folder):
    folder.mkdir(parents=True, exist_ok=True)
    target=folder/("ktb-"+now()[:10]+".sqlite3")
    if target.exists():
        return
    temp=target.with_suffix(".part")
    with closing(sqlite3.connect(temp)) as copy:
        db.backup(copy)
        copy.execute("PRAGMA secure_delete=ON")
        copy.execute("DELETE FROM sessions")
        copy.execute("DELETE FROM notifications")
        copy.commit()
        if copy.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise RuntimeError("Backup integrity check failed")
    temp.replace(target)
    for old in sorted(folder.glob("ktb-????-??-??.sqlite3"))[:-14]:
        old.unlink()
    with db:
        event(db,"backup","ok")


def tick(path):
    with WORKER, closing(sqlite3.connect(path)) as db:
        db.row_factory=sqlite3.Row
        try:
            snapshot(db,path.parent/"backups")
        except Exception:
            LOG.exception("Backup failed")
            with db:
                event(db,"backup","error")
        deliver(db)
        with db:
            event(db,"worker","ok")


async def loop(path):
    while True:
        try:
            await asyncio.to_thread(tick,path)
        except Exception:
            LOG.exception("Operations worker failed")
        await asyncio.sleep(60)


def monitor(db):
    stats={row["name"]:dict(row) for row in db.execute("SELECT * FROM operations")}
    return {"events":stats,"mail_enabled":mail_enabled(),
            "ai_configured":bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL")),
            "pending":db.execute("SELECT count(*) FROM notifications WHERE sent_at IS NULL AND attempts<5").fetchone()[0],
            "failed":db.execute("SELECT count(*) FROM notifications WHERE sent_at IS NULL AND attempts>=5").fetchone()[0],
            "server_time":now()}

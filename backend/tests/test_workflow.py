import sqlite3
import unittest
from unittest.mock import patch
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.auth import Credentials, add_user, _attempts
from backend.repositories.db import ROOT, initialize


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.sqlite3"
        initialize(self.path)
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript((ROOT / "db/seeds/sample.sql").read_text(encoding="utf-8-sig"))
            self.admin = dict(username="operator", password="temporary-test-only")
            with db:
                add_user(db, Credentials(**self.admin), "admin")
        _attempts.clear()
        self.client = self.enterContext(TestClient(create_app(self.path), base_url="http://127.0.0.1:8000"))
        self.assertEqual(self.client.post("/api/auth/login",json=self.admin).status_code,200)

    def test_accounts(self):
        with TestClient(create_app(self.path),base_url="http://127.0.0.1:8000") as c:
            for path in ["/requests","/api/requests","/api/requests/1/comparison","/api/speech"]:
                self.assertEqual(c.get(path).status_code,401)
            data=dict(username="Alice",password="local-test-password")
            self.assertEqual(c.post("/api/auth/register",json=dict(**data,role="admin")).status_code,422)
            self.assertEqual(c.post("/api/auth/register",json=data).status_code,201)
            self.assertEqual(c.get("/api/auth/me").json()["role"],"customer")
            self.assertEqual(c.get("/requests").json(),[])
            self.assertEqual(c.get("/api/requests/1").status_code,404)
            token=c.cookies["ktb_session"]
            c.post("/api/auth/logout",json={})
            self.assertEqual(c.get("/api/requests",headers={"cookie":"ktb_session="+token}).status_code,401)
            self.assertEqual(c.post("/api/auth/login",json={**data,"password":"incorrect-password"}).status_code,401)
            self.assertEqual(c.post("/api/auth/login",json=data).status_code,200)
            with closing(sqlite3.connect(self.path)) as db:
                db.execute("UPDATE sessions SET expires=0")
                db.commit()
            self.assertEqual(c.get("/api/requests").status_code,401)

    def test_isolation(self):
        url="http://127.0.0.1:8000"
        a=self.enterContext(TestClient(create_app(self.path),base_url=url))
        b=self.enterContext(TestClient(create_app(self.path),base_url=url))
        for client,name in [(a,"alice"),(b,"bob")]:
            client.post("/api/auth/register",json=dict(username=name,password="temporary-test-only"))
        body=dict(product="milk",country="KR",criteria="test",owner_id=1)
        key=a.post("/api/requests",json=body).json()["id"]
        path=f"/api/requests/{key}"
        self.assertEqual(a.get(path).json()["owner_id"],a.get("/api/auth/me").json()["id"])
        self.assertEqual(b.get("/requests").json(),[])
        self.assertEqual(b.get(path).status_code,404)
        company=dict(name="Test",domain="test.example")
        cid=self.client.post(path+"/candidates",json=company).json()["id"]
        self.assertEqual(a.get(path+"/comparison").json(),[])
        for client,denied in [(a,403),(b,404)]:
            self.assertEqual(client.put(path+"/stage",json={"stage":"ready"}).status_code,denied)
            self.assertEqual(client.post(path+"/candidates",json=company).status_code,denied)
            sub=f"/candidates/{cid}/"
            self.assertEqual(client.post(sub+"consents",json=dict(party="candidate",scope="contact",status="approved")).status_code,denied)
            self.assertEqual(client.put(sub+"assessment",json=dict(verdict="추천",reason="test")).status_code,denied)
            self.assertEqual(client.post(sub+"evidence",json=dict(url="https://test.example",checked_at="2026-01-01",finding="ok")).status_code,denied)
            self.assertEqual(client.get(sub+"introduction-status").status_code,denied)
        self.assertEqual(self.client.put(path+"/stage",json={"stage":"ready"}).status_code,200)
        self.assertEqual(len(a.get(path+"/comparison").json()),1)
        self.assertEqual(b.get(path+"/comparison").status_code,404)

    def test_access(self):
        c = self.client
        for path in ["/", "/app.js", "/style.css", "/health", "/api/health"]:
            self.assertEqual(c.get(path).status_code, 200)
        self.assertEqual(c.get("/.env").status_code, 404)
        self.assertEqual(c.get("/", headers={"Origin":"https://other.example"}).status_code, 403)
        self.assertEqual(c.post("/requests", json={}).status_code, 422)
        self.assertEqual(c.get("/requests/999").status_code, 404)

    def test_speech(self):
        c = self.client
        path = "/api/speech"
        headers = {"Content-Type": "audio/webm"}
        audio = b"\x1a\x45\xdf\xa3"
        self.assertEqual(c.get("/speech.js").status_code, 200)
        self.assertEqual(c.post(path, json={}).status_code, 415)
        self.assertEqual(c.post(path, headers=headers, content=b"bad").status_code, 422)
        self.assertEqual(c.post(path, headers=headers, content=audio + bytes(1048576)).status_code, 413)
        with patch("backend.services.speech.ready", return_value=False):
            self.assertFalse(c.get(path).json()["ready"])
            self.assertEqual(c.post(path, headers=headers, content=audio).status_code, 503)
        with patch("backend.services.speech.transcribe", return_value={"text":"포장재"}) as stt:
            self.assertEqual(c.post(path, headers=headers, content=audio).json()["text"], "포장재")
            stt.assert_called_once_with(audio, "ko")
            stt.return_value = {"text": "Packaging"}
            response = c.post(path+"?language=en", headers=headers, content=audio)
            self.assertEqual(response.json()["text"], "Packaging")
            stt.assert_called_with(audio, "en")
            self.assertEqual(c.post(path+"?language=xx", headers=headers, content=audio).status_code, 422)

    def test_services(self):
        for page in ["/", "/home.js", "/services.js", "/research.html"]:
            self.assertEqual(self.client.get(page).status_code, 200)
        for service in ["supplier", "buyer", "manufacturer", "importer", "forwarder"]:
            body = dict(service=service, product="test", country="KR", criteria="test")
            key = self.client.post("/api/requests", json=body).json()["id"]
            self.assertEqual(self.client.get(f"/api/requests/{key}").json()["service"], service)
        self.assertIsNone(self.client.get("/api/requests/1").json()["service"])

    def test_registration(self):
        c = self.client
        res = c.post("/api/requests", json=dict(product="tea", country="KR", criteria="price"))
        self.assertEqual(res.status_code, 201)
        path = "/api/requests/" + str(res.json()["id"])
        for domain, code in [("a.example", 201), ("https://WWW.A.example/x", 409)]:
            self.assertEqual(c.post(path+"/candidates", json=dict(name="A",domain=domain)).status_code, code)
        self.assertEqual(len(c.get(path+"/comparison").json()), 1)
        with TestClient(create_app(self.path), base_url="http://127.0.0.1:8000") as restarted:
            restarted.post("/api/auth/login",json=self.admin)
            self.assertEqual(restarted.get(path).json()["product"], "tea")

    def test_evaluation(self):
        c = self.client
        path = "/api/candidates/1/"
        for url, code in [("javascript:void(0)",422), ("https://a.example",201)]:
            data = dict(url=url, checked_at="2026-01-01", finding="test")
            self.assertEqual(c.post(path+"evidence", json=data).status_code, code)
        self.assertEqual(c.put(path+"assessment", json=dict(verdict="추천",reason="test")).status_code,200)
        rows = c.get("/api/requests/1/comparison").json()
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["reason"],"test")
        self.assertEqual(len(rows[0]["evidence"]),1)

    def test_consent(self):
        c = self.client
        path = "/api/candidates/1/"
        for party, scope, status, expected in [
            ("client","contact","approved",False),
            ("candidate","other","approved",False),
            ("candidate","contact","approved",True),
            ("client","contact","revoked",False),
        ]:
            data = dict(party=party, scope=scope, status=status)
            self.assertEqual(c.post(path+"consents", json=data).status_code,201)
            self.assertEqual(c.get(path+"introduction-status").json()["allowed"],expected)

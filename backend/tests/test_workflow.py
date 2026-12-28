import sqlite3
import unittest
from unittest.mock import patch
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.repositories.db import ROOT, initialize


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.sqlite3"
        initialize(self.path)
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript((ROOT / "db/seeds/sample.sql").read_text(encoding="utf-8-sig"))
        self.client = self.enterContext(TestClient(create_app(self.path), base_url="http://127.0.0.1:8000"))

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

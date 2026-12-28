import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.auth import Credentials, add_user, _attempts
from backend.main import create_app
from backend.repositories.db import initialize
from backend.services import discovery, operations


class Operations(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"ktb.sqlite3"
        initialize(self.path)
        env = dict(OPENAI_API_KEY="fake",OPENAI_MODEL="test",KTB_MAIL_ENABLED="1",
                   SMTP_HOST="smtp.example",SMTP_FROM="sender@example.org",
                   KTB_ADMIN_EMAIL="operations@example.org")
        self.enterContext(patch.dict(os.environ,env))
        self.smtp = self.enterContext(patch("smtplib.SMTP"))
        self.ai = self.enterContext(patch("openai.OpenAI")).return_value.__enter__.return_value
        creds=dict(username="operator",password="test-only-password")
        with closing(sqlite3.connect(self.path)) as db, db:
            add_user(db,Credentials(**creds),"admin")
        _attempts.clear()
        def client():
            return self.enterContext(TestClient(create_app(self.path),base_url="http://127.0.0.1:8000"))
        self.admin=client()
        self.customer=client()
        self.other=client()
        self.admin.post("/api/auth/login",json=creds)
        for c,name in [(self.customer,"alice"),(self.other,"other")]:
            c.post("/api/auth/register",json=dict(username=name,password="customer-test-password"))
        body=dict(product="<script>alert(1)</script>",country="KR",criteria="MOQ",
                  notify_email="customer@example.org",service="buyer")
        self.customer.post("/api/requests",json=body)

    def test_research_and_approval(self):
        urls=["https://www.sample.example/about","https://trade.example/profile","javascript:alert(1)"]
        refs=[Obj(type="url_citation",url=u,title="title") for u in urls]
        chunk=Obj(type="output_text",annotations=refs)
        self.ai.responses.create.return_value=Obj(output=[Obj(type="message",content=[chunk])],output_text="data")
        lead=discovery.Lead(name="Company",domain="sample.example",fit="fits",risk="check MOQ",
                            question="Samples?",citations=[0,1,2,99],match=True)
        bogus=lead.model_copy(update={"domain":"unsupported.example"})
        self.ai.responses.parse.return_value=Obj(output_parsed=Obj(companies=[lead,bogus]))
        path="/api/requests/1"
        search=path+"/discover"
        body={"confirmed":True,"language":"ko"}
        self.assertEqual(self.customer.post(search,json=body).status_code,403)
        self.assertEqual(self.admin.post(search,json={}).status_code,422)
        self.ai.responses.create.assert_not_called()
        self.assertEqual(self.admin.post(search,json=body).json()["added"],1)
        self.assertNotIn("customer@example.org",self.ai.responses.create.call_args.kwargs["input"])
        self.assertEqual(self.admin.post(search,json=body).json()["duplicates"],1)
        row=self.admin.get(path+"/comparison").json()[0]
        self.assertTrue(row["analysis"]["priority"])
        self.assertEqual(len(row["evidence"]),2)
        self.assertEqual(self.customer.get(path+"/comparison").json(),[])
        stage=path+"/stage"
        ready={"stage":"ready"}
        self.assertEqual(self.admin.put(stage,json=ready).status_code,409)
        assessment="/api/candidates/1/assessment"
        data=dict(verdict="추천",reason="reviewed")
        self.assertEqual(self.admin.put(assessment,json=data).status_code,409)
        self.assertEqual(self.admin.put(assessment,json=dict(**data,verified=True)).status_code,200)
        self.assertEqual(self.admin.put(stage,json=ready).status_code,200)
        self.assertEqual(self.admin.put(assessment,json=data).status_code,409)
        report=path+"/report"
        self.assertEqual(self.other.get(report).status_code,404)
        self.assertIn("거래처 조사 보고서",self.customer.get(report).text)
        html=self.customer.get(report+"?language=en").text
        self.assertIn("Partner research report",html)
        self.assertNotIn("<script>",html)
        self.assertNotIn("customer@example.org",html)
        self.assertIn(urls[1],html)
        self.assertEqual(self.admin.get("/api/operations").json()["pending"],2)
        self.admin.put(stage,json={"stage":"researching"})
        self.assertEqual(self.customer.get(report).status_code,404)
        self.assertEqual(self.admin.get("/api/operations").json()["pending"],1)

    def test_maps(self):
        path="/api/requests/1"
        data={"name":"A & B","domain":"ab.example"}
        cid=self.admin.post(path+"/candidates",json=data).json()["id"]
        endpoint=f"/api/candidates/{cid}/location"
        def maps():
            return self.admin.get(path+"/comparison").json()[0]["maps"]
        with patch.dict(os.environ,GOOGLE_MAPS_EMBED_KEY=""):
            self.assertIn("A+%26+B",maps()["search"])
            self.assertFalse(maps()["directions"])
            self.assertFalse(maps()["embed"])
        address={"address":"서울 강남구 1 & 2"}
        self.assertEqual(self.other.put(endpoint,json=address).status_code,404)
        self.assertEqual(self.customer.put(endpoint,json=address).status_code,403)
        self.assertEqual(self.admin.put(endpoint,json=address).status_code,200)
        with patch.dict(os.environ,GOOGLE_MAPS_EMBED_KEY="embed-test"):
            self.assertIn("/maps/embed/v1/search?key=embed-test",maps()["embed"])
            self.assertIn("destination=%EC",maps()["directions"])
        self.assertEqual(self.admin.put(endpoint,json={"map_embed":"https://example.org/maps/embed?pb=!x"}).status_code,422)
        embed="https://www.google.com/maps/embed?pb=!test"
        self.assertEqual(self.admin.put(endpoint,json=dict(address,map_embed=embed)).status_code,200)
        self.assertEqual(maps()["embed"],embed)
        self.assertEqual(self.admin.put(path+"/stage",json={"stage":"ready"}).status_code,200)
        self.assertEqual(self.admin.put(endpoint,json=address).status_code,409)
        html=self.customer.get(path+"/report?language=en").text
        self.assertIn("https://www.google.com/maps/dir/",html)
        self.assertNotIn("pb=!test",html)
        self.assertEqual(self.other.get(path+"/comparison").status_code,404)

    def test_backup_and_notifications(self):
        self.assertEqual(self.other.get("/api/operations").status_code,403)
        smtp=self.smtp.return_value.__enter__.return_value
        smtp.send_message.side_effect=OSError("offline")
        operations.tick(self.path)
        snapshots=list((self.path.parent/"backups").glob("*.sqlite3"))
        self.assertEqual(len(snapshots),1)
        with closing(sqlite3.connect(snapshots[0])) as db:
            for table,count in [("requests",1),("sessions",0),("notifications",0)]:
                self.assertEqual(db.execute("SELECT count(*) FROM "+table).fetchone()[0],count)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
        with closing(sqlite3.connect(self.path)) as db, db:
            self.assertEqual(db.execute("SELECT attempts FROM notifications").fetchone()[0],1)
            db.execute("UPDATE notifications SET next_try=0")
        smtp.send_message.side_effect=None
        operations.tick(self.path)
        self.assertEqual(smtp.send_message.call_count,2)
        self.assertEqual(smtp.send_message.call_args.args[0]["To"],"operations@example.org")
        self.assertEqual(self.admin.get("/api/operations").json()["pending"],0)
        self.assertEqual(len(list(snapshots[0].parent.glob("*.sqlite3"))),1)

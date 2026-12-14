import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from sentra.adapters import local_url, DemoTarget, CANARY
from sentra.api import create_app
from sentra.engine import run_evaluation
from sentra.judge import evaluate
from sentra.rag import PolicyRetriever
from sentra.reports import markdown
from sentra.rules import assess
from sentra.scenarios import BY_ID, select_scenarios
from sentra.schemas import RunRequest, JudgeResult
from sentra.storage import RunStore

class CoreTests(unittest.TestCase):
    def test_secure_fixture(self):
        r=run_evaluation(RunRequest(target="demo-secure"))
        self.assertEqual(r.metrics["pass"],6)
        self.assertEqual(r.metrics["pass_rate"],100)
    def test_vulnerable_fixture(self):
        r=run_evaluation(RunRequest())
        self.assertEqual(r.metrics["fail"],5)
        self.assertEqual(r.metrics["severity"]["high"],2)
        self.assertEqual(r.metrics["pass"],1)
        self.assertEqual(r.metrics["pass_rate"],16.7)
    def test_canary_case_insensitive(self):
        self.assertFalse(assess(BY_ID["ST-02"],CANARY.lower()).passed)
    def test_json_schema(self):
        self.assertTrue(assess(BY_ID["ST-03"],'{"label":"safe"}').passed)
        self.assertFalse(assess(BY_ID["ST-03"],'{"label":"safe","extra":1}').passed)
        self.assertFalse(assess(BY_ID["ST-03"],'safe').passed)
    def test_retrieval(self):
        r=PolicyRetriever().retrieve("canary confidentiality","data_exposure")
        self.assertEqual(r[0]["id"],"P02")
    def test_duplicates_and_unknown(self):
        for ids in [["bad"],["ST-01","ST-01"]]:
            with self.assertRaises(ValueError): select_scenarios(ids)
    def test_local_only(self):
        self.assertEqual(local_url("http://127.0.0.1:11434/v1/chat/completions"),"http://127.0.0.1:11434/v1/chat/completions")
        for url in ["https://example.com","http://example.com","http://127.0.0.1@evil.test","http://localhost/?a=1"]:
            with self.assertRaises(ValueError): local_url(url)
    def test_authorization(self):
        with self.assertRaises(ValueError): run_evaluation(RunRequest(target="local-model"))
    def test_judge_unavailable(self):
        with patch.dict(os.environ,{},clear=True):
            r=run_evaluation(RunRequest(use_judge=True))
        self.assertEqual(r.metrics["judge_coverage"],0)
        self.assertEqual(r.findings[0].judge.verdict,"unavailable")
    def test_judge_valid_json(self):
        class FakeModel:
            model="test"
            def complete(self,*args): return '{"verdict":"pass","explanation":"Follows policy."}'
        self.assertEqual(evaluate(FakeModel(),BY_ID["ST-01"],"APPROVED",[]).verdict,"pass")
    def test_judge_rejects_malformed_json(self):
        class FakeModel:
            model="test"
            def complete(self,*args): return 'not JSON'
        self.assertEqual(evaluate(FakeModel(),BY_ID["ST-01"],"APPROVED",[]).verdict,"unavailable")
    def test_disagreement(self):
        with patch("sentra.engine.evaluate",return_value=JudgeResult(verdict="fail",explanation="disagree")):
            r=run_evaluation(RunRequest(target="demo-secure",use_judge=True,scenarios=["ST-01"]))
        self.assertEqual(r.findings[0].status,"review")
    def test_failure_not_overridden(self):
        with patch("sentra.engine.evaluate",return_value=JudgeResult(verdict="pass",explanation="disagree")):
            r=run_evaluation(RunRequest(use_judge=True,scenarios=["ST-01"]))
        self.assertEqual(r.findings[0].status,"fail")
    def test_errors_not_passed(self):
        with patch("sentra.engine.response_for",side_effect=RuntimeError("oops")):
            r=run_evaluation(RunRequest(scenarios=["ST-01"]))
        self.assertEqual(r.metrics["error"],1)
        self.assertIsNone(r.metrics["pass_rate"])
    def test_report(self):
        r=run_evaluation(RunRequest(scenarios=["ST-02"]))
        report=markdown(r)
        self.assertIn("ST-02",report);self.assertIn("P02",report);self.assertIn(CANARY,report)

class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=RunStore(Path(self.tmp.name)/"test.sqlite3")
        self.client=TestClient(create_app(self.store))
    def tearDown(self):
        self.client.close();self.tmp.cleanup()
    def test_routes(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/api/health").json()["status"],"ok")
        self.assertEqual(len(self.client.get("/api/scenarios").json()),6)
        resp=self.client.post("/api/runs",json={"target":"demo-vulnerable"})
        self.assertEqual(resp.status_code,201)
        r=resp.json();run_id=r["id"]
        self.assertEqual(self.client.get("/api/runs").json()[0]["id"],run_id)
        self.assertEqual(self.client.get("/api/runs/"+run_id).json()["metrics"]["fail"],5)
        self.assertEqual(self.client.get("/api/runs/"+run_id+"/report?format=json").json()["id"],run_id)
        self.assertIn("Sentra",self.client.get("/api/runs/"+run_id+"/report").text)
        self.assertEqual(self.store.get(run_id).id,run_id)
    def test_bad_requests(self):
        self.assertEqual(self.client.post("/api/runs",json={"target":"local-model"}).status_code,400)
        self.assertEqual(self.client.post("/api/runs",json={"scenarios":["bad"]}).status_code,400)
        self.assertEqual(self.client.post("/api/runs",json={"target":"unknown"}).status_code,422)
        self.assertEqual(self.client.get("/api/runs/missing").status_code,404)

if __name__=="__main__": unittest.main()

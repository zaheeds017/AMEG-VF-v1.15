import os
import json
import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app.main import api
from app.verification.review import check_reply

client = TestClient(api)
base = dict(text="Mars has two moons.", mode="passage", passage="Mars has two moons called Phobos and Deimos.")
reply = dict(verdict="Supported", id="external-0", quote="Mars has two moons")


class Review(unittest.TestCase):
    def test_local_default_and_consent(self):
        with patch("app.verification.review.httpx.post") as post:
            self.assertEqual(client.post("/api/verify",json=base).json()["claims"][0]["verdict"],"Supported")
            self.assertEqual(client.post("/api/verify",json=dict(base,reviewer="gemini")).status_code,422)
            post.assert_not_called()

    def test_provider_protocols(self):
        text = json.dumps(reply)
        for name, fixture, header in [
            ("openai", {"choices":[{"message":{"content":text}}]}, "Authorization"),
            ("gemini", {"candidates":[{"content":{"parts":[{"text":text}]}}]}, "x-goog-api-key"),
            ("anthropic", {"content":[{"text":text}]}, "x-api-key")]:
            with self.subTest(name=name), patch.dict(os.environ,{name.upper()+"_API_KEY":"test-only"}), patch("app.verification.review.httpx.post") as post:
                post.return_value.json.return_value=fixture
                r=client.post("/api/verify",json=dict(base,reviewer=name,cloud_consent=True)).json()
                self.assertIn(header,post.call_args.kwargs["headers"])
                self.assertNotIn("test-only",json.dumps(r)+client.get("/api/health").text)
                self.assertEqual(r["claims"][0]["review"]["status"],"agreed")
                self.assertEqual(r["summary"]["Supported"],1)
                self.assertEqual(r["external_requests"],1)

    @patch.dict(os.environ,{"OPENAI_API_KEY":"test-only"})
    def test_failure_and_disagreement(self):
        for response in [dict(reply,id="unknown"),dict(reply,quote="Made up quotation"),dict(reply,verdict="Refuted"),{},httpx.ReadTimeout("timeout")]:
            with patch("app.verification.review.request_review",side_effect=[response]):
                r=client.post("/api/verify",json=dict(base,reviewer="openai",cloud_consent=True)).json()
                self.assertEqual(r["summary"]["Uncertain"],1)
                self.assertEqual(r["graph"]["nodes"][-1]["label"],"Uncertain")

    @patch.dict(os.environ,{"OPENAI_API_KEY":"test-only"})
    def test_no_promotion(self):
        with patch("app.verification.review.request_review") as call:
            r=client.post("/api/verify",json=dict(base,strict=True,reviewer="openai",cloud_consent=True)).json()
            self.assertEqual(r["claims"][0]["review"]["status"],"skipped")
            call.assert_not_called()

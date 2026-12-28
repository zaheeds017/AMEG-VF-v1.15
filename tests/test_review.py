import os
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app.main import api
from app.verification.review import DEFAULTS, config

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


class ModelSettings(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("app.verification.review.ROOT", self.root))
        self.enterContext(patch.dict(os.environ))
        for provider in DEFAULTS:
            for suffix in ("_MODEL", "_API_KEY"):
                os.environ.pop(provider.upper() + suffix, None)

    @patch("app.verification.review.httpx.post")
    def test_gemini_resource_name_from_file(self, post):
        (self.root / ".env").write_text(
            'GEMINI_MODEL="models/gemini-3.5-flash-lite"\nGEMINI_API_KEY=test-only\n')
        post.return_value.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": json.dumps(reply)}]}}]}
        r = client.post("/api/verify", json=dict(base, reviewer="gemini", cloud_consent=True))
        self.assertEqual(r.json()["claims"][0]["review"]["status"], "agreed")
        post.assert_called_once()
        self.assertEqual(post.call_args.args[0],
                         "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent")

    def test_gemini_default_and_upgrade(self):
        expected = "gemini-3.5-flash-lite"
        self.assertEqual(config("gemini")[0], expected)
        (self.root / ".env").write_text("GEMINI_MODEL=gemini-2.5-flash\nGEMINI_API_KEY=test-only\n")
        self.assertEqual(config("gemini"), (expected, "test-only"))
        os.environ["GEMINI_MODEL"] = "models/gemini-2.5-flash"
        self.assertEqual(client.get("/api/health").json()["reviewers"]["gemini"]["model"], expected)
        os.environ["GEMINI_MODEL"] = "gemini-3.1-flash-lite"
        self.assertEqual(config("gemini")[0], "gemini-3.1-flash-lite")

    def test_defaults_and_quoted_environment_overrides(self):
        for name, default in DEFAULTS.items():
            setting = name.upper() + "_MODEL"
            os.environ[setting] = "  "
            self.assertEqual(config(name)[0], default)
        os.environ["OPENAI_MODEL"] = ' "ft:gpt-4o-mini-2024-07-18:org::abc123" '
        self.assertEqual(config("openai")[0], "ft:gpt-4o-mini-2024-07-18:org::abc123")
        os.environ["ANTHROPIC_MODEL"] = "'claude-sonnet-4-5'"
        self.assertEqual(config("anthropic")[0], "claude-sonnet-4-5")

    @patch("app.verification.review.httpx.post")
    def test_invalid_setting_is_actionable_and_private(self, post):
        (self.root / ".env").write_text("GEMINI_MODEL=Wrong Display Name\nGEMINI_API_KEY=test-secret\n")
        note = client.get("/api/health").json()["reviewers"]["gemini"]["error"]
        self.assertIn("GEMINI_MODEL in .env", note)
        self.assertNotIn("Wrong Display Name", note)
        for value in ("models/", "models/../other", "models/models/gemini", "models/..",
                      "https://example.org/private", "bad:generateContent", "sk-example", "test-secret"):
            with self.subTest(value=value):
                os.environ["GEMINI_MODEL"] = value
                info = client.get("/api/health").json()["reviewers"]["gemini"]
                self.assertFalse(info["configured"])
                self.assertIn("GEMINI_MODEL in the process environment", info["error"])
                r = client.post("/api/verify", json=dict(base, reviewer="gemini", cloud_consent=True))
                self.assertEqual(r.status_code, 422)
                self.assertEqual(r.json()["detail"], info["error"])
                self.assertNotIn(value, json.dumps(info) + r.text)
                self.assertNotIn("test-secret", json.dumps(info) + r.text)
        self.assertEqual(client.post("/api/verify", json=base).status_code, 200)
        post.assert_not_called()

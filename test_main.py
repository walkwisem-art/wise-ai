import json
import os
import unittest
from unittest.mock import patch

import main


class WiseAITests(unittest.TestCase):
    def setUp(self):
        main.limiter.reset()
        self.client = main.app.test_client()

    def test_homepage_contains_wise_ai_brand(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"WISE", response.data)
        self.assertIn(b"AI", response.data)
        self.assertIn(b"sent to OpenAI", response.data)
        self.assertIn(b"Learning level (optional)", response.data)
        self.assertIn(b"I confirm that I am 18 or older", response.data)
        self.assertIn(b"Subject (optional)", response.data)
        self.assertIn(b'rel="manifest" href="/manifest.webmanifest"', response.data)
        self.assertIn(b"Add to Home Screen", response.data)
        self.assertIn("nonce-", response.headers["Content-Security-Policy"])
        self.assertIn(b'<script nonce="', response.data)
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_mobile_app_manifest_and_icon_are_available(self):
        response = self.client.get("/manifest.webmanifest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/manifest+json")
        self.assertEqual(response.json["name"], "WISE AI")
        self.assertEqual(response.json["display"], "standalone")
        icon = self.client.get("/static/wise-ai-icon.svg")
        self.assertEqual(icon.status_code, 200)
        self.assertIn(b"<svg", icon.data)
        icon.close()

    def test_status_reports_demo_mode_without_key(self):
        with patch.dict(os.environ, {"WISE_AI_API_KEY": "", "WISE_AI_ENABLED": "1"}):
            response = self.client.get("/api/status")
        self.assertEqual(response.json, {"ai_enabled": False, "version": "0.1.0"})

    def test_status_requires_explicit_ai_enable_and_api_key(self):
        with patch.dict(
            os.environ,
            {"WISE_AI_API_KEY": "test-key", "WISE_AI_ENABLED": "1"},
        ):
            enabled = self.client.get("/api/status")
        with patch.dict(
            os.environ,
            {"WISE_AI_API_KEY": "test-key", "WISE_AI_ENABLED": "0"},
        ):
            disabled = self.client.get("/api/status")
        self.assertEqual(enabled.json, {"ai_enabled": True, "version": "0.1.0"})
        self.assertEqual(disabled.json, {"ai_enabled": False, "version": "0.1.0"})

    def test_health_endpoint_is_available(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok", "version": "0.1.0"})

    def test_explain_rejects_missing_or_oversized_topic(self):
        self.assertEqual(
            self.client.post(
                "/api/explain",
                json={"topic": "  ", "adult_confirmed": True},
            ).status_code,
            400,
        )
        response = self.client.post(
            "/api/explain",
            json={"topic": "x" * 501, "adult_confirmed": True},
        )
        self.assertEqual(response.status_code, 400)

    def test_explain_requires_18_plus_self_confirmation(self):
        response = self.client.post("/api/explain", json={"topic": "fractions"})
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            "/api/explain",
            json={"topic": "fractions", "adult_confirmed": False},
        )
        self.assertEqual(response.status_code, 403)

    def test_explain_rejects_unlisted_level_or_subject(self):
        response = self.client.post(
            "/api/explain",
            json={
                "topic": "fractions",
                "level": "invented level",
                "adult_confirmed": True,
            },
        )
        self.assertEqual(response.status_code, 400)
        response = self.client.post(
            "/api/explain",
            json={
                "topic": "fractions",
                "subject": "invented subject",
                "adult_confirmed": True,
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_demo_response_is_transparent(self):
        with patch.dict(os.environ, {"WISE_AI_API_KEY": "", "WISE_AI_ENABLED": "0"}):
            response = self.client.post(
                "/api/explain",
                json={
                    "topic": "fractions",
                    "language": "Spanish",
                    "adult_confirmed": True,
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["demo"])
        self.assertIn("not an AI-generated answer", response.json["explanation"])

    def test_configured_provider_returns_generated_answer(self):
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return (
                    b'{"output":[{"type":"reasoning"},'
                    b'{"type":"message","content":['
                    b'{"type":"output_text","text":"A detailed answer."},'
                    b'{"type":"output_text","text":"More detail."}]}]}'
                )

        with (
            patch.dict(
                os.environ,
                {"WISE_AI_API_KEY": "test-key", "WISE_AI_ENABLED": "1"},
            ),
            patch("main.urlopen", return_value=FakeResponse()) as provider_request,
        ):
            response = self.client.post(
                "/api/explain",
                json={
                    "topic": "fractions",
                    "language": "English",
                    "level": "Intermediate",
                    "subject": "Math",
                    "adult_confirmed": True,
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json["demo"])
        self.assertEqual(
            response.json["explanation"], "A detailed answer.\nMore detail."
        )
        payload = json.loads(provider_request.call_args.args[0].data)
        self.assertEqual(
            provider_request.call_args.args[0].full_url,
            "https://api.openai.com/v1/responses",
        )
        self.assertIn("Learning level: Intermediate", payload["input"])
        self.assertIn("Subject: Math", payload["input"])
        self.assertIn("Check yourself", payload["instructions"])
        self.assertFalse(payload["store"])

    def test_api_key_alone_does_not_enable_ai(self):
        with (
            patch.dict(
                os.environ,
                {"WISE_AI_API_KEY": "test-key", "WISE_AI_ENABLED": "0"},
            ),
            patch("main.urlopen") as provider_request,
        ):
            response = self.client.post(
                "/api/explain",
                json={"topic": "fractions", "adult_confirmed": True},
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["demo"])
        provider_request.assert_not_called()

    def test_explain_endpoint_is_rate_limited(self):
        with patch.dict(os.environ, {"WISE_AI_API_KEY": "", "WISE_AI_ENABLED": "0"}):
            responses = [
                self.client.post(
                    "/api/explain",
                    json={"topic": "fractions", "adult_confirmed": True},
                )
                for _ in range(11)
            ]
        self.assertEqual(responses[-1].status_code, 429)
        self.assertIn("Too many requests", responses[-1].json["error"])


if __name__ == "__main__":
    unittest.main()

"""Security integration tests for CareSim AI."""

import base64
import unittest

from dataclasses import replace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

from app.rate_limiter import (
    RateLimitResult,
    RateLimitUnavailableError,
)


class TestSecurity(unittest.TestCase):

    def setUp(self):

        self.config = replace(
            settings,
            demo_auth_required=True,
            demo_username="reviewer",
            demo_password="synthetic-test-password-123",
            hosted_environment=False,
        )

        self.patches = [
            patch(
                "app.security.settings",
                self.config,
            ),
            patch(
                "app.security_middleware.settings",
                self.config,
            ),
        ]

        for patcher in self.patches:
            patcher.start()
            self.addCleanup(patcher.stop)

        self.client = TestClient(app)

        self.addCleanup(self.client.close)

        credentials = base64.b64encode(
            b"reviewer:synthetic-test-password-123"
        ).decode("ascii")

        self.headers = {
            "Authorization": f"Basic {credentials}"
        }

    def test_missing_credentials(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 401)

        self.assertIn(
            "www-authenticate",
            response.headers,
        )

    def test_invalid_credentials(self):

        response = self.client.get(
            "/api/health",
            auth=("reviewer", "incorrect-password"),
        )

        self.assertEqual(response.status_code, 401)

    def test_valid_credentials(self):

        response = self.client.get(
            "/api/health",
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 200)

    def test_malformed_credentials(self):

        response = self.client.get(
            "/api/health",
            headers={
                "Authorization": "Basic invalid!!!"
            },
        )

        self.assertEqual(response.status_code, 401)

    def test_security_headers(self):

        response = self.client.get(
            "/api/health",
            headers=self.headers,
        )

        self.assertEqual(
            response.headers["x-content-type-options"],
            "nosniff",
        )

        self.assertEqual(
            response.headers["x-frame-options"],
            "DENY",
        )

        self.assertEqual(
            response.headers["referrer-policy"],
            "no-referrer",
        )

        self.assertEqual(
            response.headers["cache-control"],
            "no-store",
        )

    def test_oversized_request(self):

        response = self.client.post(
            "/api/chat",
            content=b"x" * 17000,
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 413)

    @patch(
        "app.security_middleware.get_rate_limiter"
    )
    def test_rate_limit_exceeded(self, get_limiter):

        limiter = Mock()

        limiter.check.return_value = RateLimitResult(
            allowed=False,
            retry_after=30,
        )

        get_limiter.return_value = limiter

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": "test-session",
                "message": "Good morning Margaret.",
            },
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 429)

        self.assertEqual(
            response.headers["retry-after"],
            "30",
        )

    @patch(
        "app.security_middleware.get_rate_limiter"
    )
    def test_rate_limiter_unavailable(self, get_limiter):

        get_limiter.side_effect = (
            RateLimitUnavailableError(
                "Redis unavailable."
            )
        )

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": "test-session",
                "message": "Good morning Margaret.",
            },
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 503)

    @patch(
        "app.security_middleware.get_rate_limiter"
    )
    def test_stop_exempt_from_rate_limit(
        self,
        get_limiter,
    ):

        response = self.client.post(
            "/api/session/start",
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 201)

        sid = response.json()["session_id"]

        try:

            response = self.client.post(
                f"/api/session/{sid}/stop",
                headers=self.headers,
            )

            self.assertEqual(response.status_code, 200)

            self.assertEqual(
                response.json()["status"],
                "paused",
            )

            get_limiter.assert_not_called()

        finally:

            self.client.delete(
                f"/api/session/{sid}",
                headers=self.headers,
            )

    @patch(
        "app.security_middleware.get_rate_limiter"
    )
    def test_unauthorized_request_skips_rate_limiter(
        self,
        get_limiter,
    ):

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": "test-session",
                "message": "Good morning.",
            },
        )

        self.assertEqual(response.status_code, 401)

        get_limiter.assert_not_called()


if __name__ == "__main__":

    unittest.main()
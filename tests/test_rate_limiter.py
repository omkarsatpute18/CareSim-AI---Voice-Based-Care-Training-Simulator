"""Unit tests for distributed rate limiting."""

import unittest

from unittest.mock import Mock, patch

from app.rate_limiter import (
    RedisRateLimiter,
    RateLimitUnavailableError,
    RATE_LIMIT_SCRIPT,
)


class TestRedisRateLimiter(unittest.TestCase):

    def setUp(self):

        self.client = Mock()

        self.limiter = RedisRateLimiter(
            client=self.client,
            minute_limit=3,
            day_limit=30,
            prefix="test:",
        )

    def test_request_allowed(self):

        self.client.eval.return_value = [1, 0]

        result = self.limiter.check()

        self.assertTrue(result.allowed)

        self.assertEqual(result.retry_after, 0)

    def test_minute_limit_exceeded(self):

        self.client.eval.return_value = [0, 35]

        result = self.limiter.check()

        self.assertFalse(result.allowed)

        self.assertEqual(result.retry_after, 35)

    def test_daily_limit_exceeded(self):

        self.client.eval.return_value = [0, 3600]

        result = self.limiter.check()

        self.assertFalse(result.allowed)

        self.assertEqual(result.retry_after, 3600)

    def test_redis_failure(self):

        self.client.eval.side_effect = RuntimeError(
            "Redis unavailable"
        )

        with self.assertRaises(
            RateLimitUnavailableError
        ):

            self.limiter.check()

    def test_invalid_response(self):

        self.client.eval.return_value = None

        with self.assertRaises(
            RateLimitUnavailableError
        ):

            self.limiter.check()

    def test_invalid_decision(self):

        self.client.eval.return_value = [5, 0]

        with self.assertRaises(
            RateLimitUnavailableError
        ):

            self.limiter.check()

    def test_invalid_configuration(self):

        with self.assertRaises(ValueError):

            RedisRateLimiter(
                client=self.client,
                minute_limit=0,
            )

    def test_atomic_script_arguments(self):

        self.client.eval.return_value = [1, 0]

        with patch(
            "app.rate_limiter.time.time",
            return_value=120,
        ):

            self.limiter.check()

        self.client.eval.assert_called_once_with(
            RATE_LIMIT_SCRIPT,
            keys=[
                "test:{demo}:minute:2",
                "test:{demo}:day:0",
            ],
            args=[
                "3",
                "30",
                "60",
                "86280",
            ],
        )


if __name__ == "__main__":

    unittest.main()
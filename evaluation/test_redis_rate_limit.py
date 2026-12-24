"""Live distributed rate-limit verification."""

import time

from uuid import uuid4
from unittest.mock import patch

from upstash_redis import Redis

from app.config import settings
from app.rate_limiter import RedisRateLimiter


def main():

    print("=" * 60)
    print("CARESIM AI - LIVE REDIS RATE LIMIT TEST")
    print("=" * 60)

    client_a = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    client_b = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    prefix = f"caresim:rate-test:{uuid4()}:"

    limiter_a = RedisRateLimiter(
        client=client_a,
        minute_limit=3,
        day_limit=4,
        prefix=prefix,
    )

    limiter_b = RedisRateLimiter(
        client=client_b,
        minute_limit=3,
        day_limit=4,
        prefix=prefix,
    )

    # Freeze the logical clock to avoid crossing
    # a real minute boundary during testing.

    now = int(time.time())
    now = (now // 86400) * 86400 + 120

    minute_key = (
        f"{prefix}{{demo}}:minute:{now // 60}"
    )

    next_minute_key = (
        f"{prefix}{{demo}}:minute:{(now + 60) // 60}"
    )

    day_key = (
        f"{prefix}{{demo}}:day:{now // 86400}"
    )

    try:

        with patch(
            "app.rate_limiter.time.time",
            return_value=now,
        ):

            assert limiter_a.check().allowed
            assert limiter_b.check().allowed
            assert limiter_a.check().allowed

            print("Initial requests allowed: PASSED")

            result = limiter_b.check()

            assert not result.allowed
            assert result.retry_after > 0

            print("Shared minute limit: PASSED")

            assert int(client_a.get(minute_key)) == 3
            assert int(client_b.get(day_key)) == 3

            print("Cross-instance counters: PASSED")

            assert client_a.ttl(minute_key) > 0
            assert client_a.ttl(day_key) > 0

            print("Counter expiration configured: PASSED")

        with patch(
            "app.rate_limiter.time.time",
            return_value=now + 60,
        ):

            assert limiter_b.check().allowed

            print("New minute window: PASSED")

            result = limiter_a.check()

            assert not result.allowed
            assert result.retry_after > 0

            assert int(client_b.get(day_key)) == 4

            print("Shared daily limit: PASSED")

    finally:

        client_a.delete(minute_key)
        client_a.delete(next_minute_key)
        client_a.delete(day_key)

    print("Temporary test data cleanup: PASSED")

    print("\n" + "=" * 60)
    print("ALL REDIS RATE LIMIT CHECKS PASSED")
    print("=" * 60)

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
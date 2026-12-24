"""Distributed demonstration rate limiting for CareSim AI."""

import time

from dataclasses import dataclass
from functools import lru_cache

from upstash_redis import Redis

from app.config import settings


RATE_LIMIT_SCRIPT = """
local minute_count = tonumber(
    redis.call("GET", KEYS[1]) or "0"
)

local day_count = tonumber(
    redis.call("GET", KEYS[2]) or "0"
)

local minute_limit = tonumber(ARGV[1])
local day_limit = tonumber(ARGV[2])

if day_count >= day_limit then
    return {0, redis.call("TTL", KEYS[2])}
end

if minute_count >= minute_limit then
    return {0, redis.call("TTL", KEYS[1])}
end

local minute_updated = redis.call("INCR", KEYS[1])

if minute_updated == 1 then
    redis.call("EXPIRE", KEYS[1], tonumber(ARGV[3]))
end

local day_updated = redis.call("INCR", KEYS[2])

if day_updated == 1 then
    redis.call("EXPIRE", KEYS[2], tonumber(ARGV[4]))
end

return {1, 0}
"""


class RateLimitUnavailableError(RuntimeError):
    """Raised when distributed rate limiting is unavailable."""


@dataclass(frozen=True)
class RateLimitResult:

    allowed: bool

    retry_after: int = 0


class RedisRateLimiter:

    def __init__(
        self,
        client: Redis,
        minute_limit: int = 3,
        day_limit: int = 30,
        prefix: str = "caresim:rate-limit:",
    ):

        if minute_limit <= 0 or day_limit <= 0:
            raise ValueError(
                "Rate limits must be positive."
            )

        self.client = client
        self.minute_limit = minute_limit
        self.day_limit = day_limit
        self.prefix = prefix

    def check(self) -> RateLimitResult:
        """Atomically enforce shared minute and daily limits."""

        now = int(time.time())

        minute_window = now // 60
        day_window = now // 86400

        minute_key = (
            f"{self.prefix}{{demo}}:minute:{minute_window}"
        )

        day_key = (
            f"{self.prefix}{{demo}}:day:{day_window}"
        )

        minute_ttl = 60 - (now % 60)

        day_ttl = 86400 - (now % 86400)

        try:

            result = self.client.eval(
                RATE_LIMIT_SCRIPT,
                keys=[
                    minute_key,
                    day_key,
                ],
                args=[
                    str(self.minute_limit),
                    str(self.day_limit),
                    str(minute_ttl),
                    str(day_ttl),
                ],
            )

            if not isinstance(result, (list, tuple)):
                raise ValueError(
                    "Invalid rate limiter response."
                )

            if len(result) != 2:
                raise ValueError(
                    "Unexpected rate limiter response."
                )

            decision = int(result[0])

            if decision not in {0, 1}:
                raise ValueError(
                    "Invalid rate limiter decision."
                )

            return RateLimitResult(
                allowed=decision == 1,
                retry_after=(
                    0 if decision == 1
                    else max(1, int(result[1]))
                ),
            )

        except Exception as exc:

            raise RateLimitUnavailableError(
                "Demonstration rate limiting is unavailable."
            ) from exc


@lru_cache(maxsize=1)
def get_rate_limiter() -> RedisRateLimiter:

    settings.validate_storage()

    if settings.session_storage != "redis":

        raise RateLimitUnavailableError(
            "Distributed rate limiting requires Redis."
        )

    client = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    return RedisRateLimiter(
        client=client,
        minute_limit=settings.demo_requests_per_minute,
        day_limit=settings.demo_requests_per_day,
    )
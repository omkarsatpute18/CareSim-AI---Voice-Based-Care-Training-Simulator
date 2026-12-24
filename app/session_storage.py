"""Session storage backends for CareSim AI."""

from threading import RLock
from typing import Protocol

from upstash_redis import Redis

from app.schemas import TrainingSession


# Atomically update an existing Redis session only when
# its current revision matches the expected revision.

COMPARE_AND_SET_SCRIPT = """
local current = redis.call("GET", KEYS[1])

if not current then
    return 0
end

local stored = cjson.decode(current)
local revision = tonumber(stored.revision or 0)
local expected = tonumber(ARGV[1])

if revision ~= expected then
    return 0
end

local replacement = cjson.decode(ARGV[2])

if tonumber(replacement.revision) ~= expected + 1 then
    return 0
end

redis.call(
    "SET",
    KEYS[1],
    ARGV[2],
    "EX",
    tonumber(ARGV[3])
)

return 1
"""


class SessionStorage(Protocol):
    """Common interface for session storage backends."""

    def get(
        self,
        session_id: str,
    ) -> TrainingSession | None:
        ...

    def save(
        self,
        session: TrainingSession,
    ) -> None:
        ...

    def compare_and_set(
        self,
        session: TrainingSession,
        expected_revision: int,
    ) -> bool:
        ...

    def delete(
        self,
        session_id: str,
    ) -> bool:
        ...


class MemorySessionStorage:
    """Process-local storage for development and testing."""

    def __init__(self):

        self._sessions = {}
        self._lock = RLock()

    def get(
        self,
        session_id: str,
    ) -> TrainingSession | None:

        with self._lock:

            session = self._sessions.get(session_id)

            if session is None:
                return None

            return session.model_copy(deep=True)

    def save(
        self,
        session: TrainingSession,
    ) -> None:

        with self._lock:

            self._sessions[session.session_id] = (
                session.model_copy(deep=True)
            )

    def compare_and_set(
        self,
        session: TrainingSession,
        expected_revision: int,
    ) -> bool:

        with self._lock:

            current = self._sessions.get(
                session.session_id
            )

            if current is None:
                return False

            if current.revision != expected_revision:
                return False

            if session.revision != expected_revision + 1:
                return False

            self._sessions[session.session_id] = (
                session.model_copy(deep=True)
            )

            return True

    def delete(
        self,
        session_id: str,
    ) -> bool:

        with self._lock:

            return (
                self._sessions.pop(session_id, None)
                is not None
            )


class RedisSessionStorage:
    """Shared session storage for serverless deployment."""

    def __init__(
        self,
        client: Redis,
        ttl_seconds: int = 1800,
        prefix: str = "caresim:session:",
    ):

        if ttl_seconds <= 0:

            raise ValueError(
                "Session TTL must be positive."
            )

        self.client = client
        self.ttl_seconds = ttl_seconds
        self.prefix = prefix

    def _key(
        self,
        session_id: str,
    ) -> str:

        return f"{self.prefix}{session_id}"

    def get(
        self,
        session_id: str,
    ) -> TrainingSession | None:

        raw = self.client.get(
            self._key(session_id)
        )

        if raw is None:
            return None

        return TrainingSession.model_validate_json(raw)

    def save(
        self,
        session: TrainingSession,
    ) -> None:

        self.client.set(
            self._key(session.session_id),
            session.model_dump_json(),
            ex=self.ttl_seconds,
        )

    def compare_and_set(
        self,
        session: TrainingSession,
        expected_revision: int,
    ) -> bool:

        if session.revision != expected_revision + 1:
            return False

        result = self.client.eval(
            COMPARE_AND_SET_SCRIPT,
            keys=[
                self._key(session.session_id)
            ],
            args=[
                str(expected_revision),
                session.model_dump_json(),
                str(self.ttl_seconds),
            ],
        )

        return int(result) == 1

    def delete(
        self,
        session_id: str,
    ) -> bool:

        return bool(
            self.client.delete(
                self._key(session_id)
            )
        )


def create_session_storage() -> SessionStorage:
    """Create the configured session storage backend."""

    from app.config import settings

    settings.validate_storage()

    if settings.session_storage == "redis":

        client = Redis(
            url=settings.redis_rest_url,
            token=settings.redis_rest_token,
        )

        return RedisSessionStorage(
            client=client,
            ttl_seconds=settings.session_ttl_seconds,
        )

    return MemorySessionStorage()
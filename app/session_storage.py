"""Session storage backends for CareSim AI."""

from threading import RLock
from typing import Protocol

from upstash_redis import Redis

from app.schemas import TrainingSession


class SessionStorage(Protocol):
    """Common interface for session storage backends."""

    def get(self, session_id: str) -> TrainingSession | None:
        ...

    def save(self, session: TrainingSession) -> None:
        ...

    def delete(self, session_id: str) -> bool:
        ...


class MemorySessionStorage:
    """Process-local storage for development and testing."""

    def __init__(self):
        self._sessions = {}
        self._lock = RLock()

    def get(self, session_id: str):
        with self._lock:
            session = self._sessions.get(session_id)

            if session is None:
                return None

            return session.model_copy(deep=True)

    def save(self, session: TrainingSession):
        with self._lock:
            self._sessions[session.session_id] = (
                session.model_copy(deep=True)
            )

    def delete(self, session_id: str) -> bool:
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
            raise ValueError("Session TTL must be positive.")

        self.client = client
        self.ttl_seconds = ttl_seconds
        self.prefix = prefix

    def _key(self, session_id: str) -> str:
        return f"{self.prefix}{session_id}"

    def get(self, session_id: str):
        raw = self.client.get(self._key(session_id))

        if raw is None:
            return None

        return TrainingSession.model_validate_json(raw)

    def save(self, session: TrainingSession):
        self.client.set(
            self._key(session.session_id),
            session.model_dump_json(),
            ex=self.ttl_seconds,
        )

    def delete(self, session_id: str) -> bool:
        return bool(
            self.client.delete(self._key(session_id))
        )

def create_session_storage():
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
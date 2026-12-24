"""Verify session persistence across Redis storage instances."""

from uuid import uuid4

from upstash_redis import Redis

from app.config import settings
from app.schemas import (
    TrainingSession,
    ConversationMessage,
    MessageRole,
    SessionStatus,
)
from app.session_storage import RedisSessionStorage


def main():
    prefix = f"caresim:persistence-test:{uuid4()}:"

    writer = RedisSessionStorage(
        client=Redis(
            url=settings.redis_rest_url,
            token=settings.redis_rest_token,
        ),
        ttl_seconds=60,
        prefix=prefix,
    )

    reader = RedisSessionStorage(
        client=Redis(
            url=settings.redis_rest_url,
            token=settings.redis_rest_token,
        ),
        ttl_seconds=60,
        prefix=prefix,
    )

    session = TrainingSession()

    try:
        print("=" * 50)
        print("CARESIM AI - REDIS PERSISTENCE TEST")
        print("=" * 50)

        session.history.append(
            ConversationMessage(
                role=MessageRole.STUDENT,
                content="I will bring you a warm blue towel.",
            )
        )

        session.history.append(
            ConversationMessage(
                role=MessageRole.MARGARET,
                content="That would be lovely, thank you.",
            )
        )

        session.turn_count = 1
        session.resident_state.trust = 70
        session.resident_state.comfort = 60
        session.token_usage.input_tokens = 100
        session.token_usage.output_tokens = 20

        writer.save(session)
        print("Session creation: PASSED")

        restored = reader.get(session.session_id)

        assert restored is not None
        assert restored == session
        print("Cross-instance restoration: PASSED")

        assert "blue towel" in restored.history[0].content
        print("Conversation memory: PASSED")

        assert restored.resident_state.trust == 70
        assert restored.resident_state.comfort == 60
        print("Resident state: PASSED")

        assert restored.turn_count == 1
        assert restored.token_usage.total_tokens == 120
        print("Turn and token tracking: PASSED")

        restored.status = SessionStatus.PAUSED
        reader.save(restored)

        paused = writer.get(session.session_id)

        assert paused is not None
        assert paused.status == SessionStatus.PAUSED
        print("Safety status persistence: PASSED")

        assert writer.delete(session.session_id)
        assert reader.get(session.session_id) is None
        print("Cross-instance deletion: PASSED")

        print("\nALL REDIS PERSISTENCE CHECKS PASSED")

    finally:
        writer.delete(session.session_id)


if __name__ == "__main__":
    main()
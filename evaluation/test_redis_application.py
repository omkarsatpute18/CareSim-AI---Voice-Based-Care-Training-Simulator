"""Live Redis application integration test for CareSim AI."""

from uuid import uuid4
from unittest.mock import Mock

from upstash_redis import Redis

from app.config import settings
from app.conversation_engine import ConversationEngine
from app.llm_client import LLMResult

from app.schemas import (
    SafetyResult,
    SessionStatus,
)

from app.session_manager import (
    SessionManager,
    SessionStateError,
    SessionConflictError,
    SessionNotFoundError,
)

from app.session_storage import RedisSessionStorage


def require(condition, message):

    if not condition:
        raise AssertionError(message)


def main():

    print("=" * 60)
    print("CARESIM AI - LIVE REDIS APPLICATION TEST")
    print("=" * 60)

    if not settings.redis_rest_url.strip():
        raise ValueError("Redis URL is missing.")

    if not settings.redis_rest_token.strip():
        raise ValueError("Redis token is missing.")

    client_a = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    client_b = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    prefix = f"caresim:application-test:{uuid4()}:"

    storage_a = RedisSessionStorage(
        client=client_a,
        ttl_seconds=180,
        prefix=prefix,
    )

    storage_b = RedisSessionStorage(
        client=client_b,
        ttl_seconds=180,
        prefix=prefix,
    )

    manager_a = SessionManager(storage=storage_a)
    manager_b = SessionManager(storage=storage_b)

    llm = Mock()

    llm.generate.return_value = LLMResult(
        content="A warm blue towel would be lovely.",
        input_tokens=450,
        output_tokens=100,
    )

    safety = Mock()

    safety.check.return_value = SafetyResult(
        triggered=False
    )

    engine_a = ConversationEngine(
        manager=manager_a,
        client=llm,
        safety=safety,
    )

    engine_b = ConversationEngine(
        manager=manager_b,
        client=llm,
        safety=safety,
    )

    session = engine_a.start_session()

    sid = session.session_id

    try:

        # CHECK 1: Cross-instance session retrieval.

        restored = manager_b.get_session(sid)

        require(
            restored.revision == 0,
            "Unexpected initial revision.",
        )

        require(
            restored.status == SessionStatus.ACTIVE,
            "Session is not active.",
        )

        require(
            len(restored.history) == 1,
            "Initial greeting is missing.",
        )

        print("Cross-instance session retrieval: PASSED")

        # CHECK 2: Persist a conversation turn.

        engine_a.chat(
            sid,
            "I will bring you a warm blue towel.",
        )

        restored = manager_b.get_session(sid)

        require(
            restored.turn_count == 1,
            "Conversation turn was not persisted.",
        )

        require(
            restored.revision == 1,
            "Revision was not incremented.",
        )

        require(
            restored.token_usage.total_tokens == 550,
            "Token usage was not preserved.",
        )

        print("Conversation persistence: PASSED")

        # CHECK 3: Verify memory across instances.

        llm.generate.return_value = LLMResult(
            content="You promised me a warm blue towel.",
            input_tokens=500,
            output_tokens=50,
        )

        engine_b.chat(
            sid,
            "What did I promise to bring you?",
        )

        messages = llm.generate.call_args.args[0]

        require(
            any(
                message["role"] == "user"
                and "warm blue towel" in message["content"]
                for message in messages
            ),
            "Previous conversation is missing from model context.",
        )

        restored = manager_a.get_session(sid)

        require(
            restored.turn_count == 2,
            "Second conversation turn is missing.",
        )

        require(
            restored.revision == 2,
            "Unexpected revision after second turn.",
        )

        print("Cross-instance conversation memory: PASSED")

        # CHECK 4: Reject an outdated session snapshot.

        stale = manager_a.get_session(sid)
        latest = manager_b.get_session(sid)

        latest.resident_state.trust = 75

        manager_b.save_session(latest)

        stale.resident_state.trust = 20

        try:

            manager_a.save_session(stale)

        except SessionConflictError:

            pass

        else:

            raise AssertionError(
                "Outdated session update was accepted."
            )

        restored = manager_a.get_session(sid)

        require(
            restored.resident_state.trust == 75,
            "Newer resident state was overwritten.",
        )

        print("Application-level stale write rejection: PASSED")

        # CHECK 5: Simulate a safety pause during generation.

        def generate_after_pause(messages):

            manager_b.pause_session(sid)

            return LLMResult(
                content="Thank you.",
                input_tokens=450,
                output_tokens=100,
            )

        llm.generate.side_effect = generate_after_pause

        try:

            engine_a.chat(
                sid,
                "Would you prefer to wait?",
            )

        except SessionStateError:

            pass

        else:

            raise AssertionError(
                "Late conversation response was accepted."
            )

        restored = manager_b.get_session(sid)

        require(
            restored.status == SessionStatus.PAUSED,
            "Safety pause was overwritten.",
        )

        require(
            restored.turn_count == 2,
            "Late conversation response was persisted.",
        )

        require(
            restored.revision == 4,
            "Unexpected revision after safety pause.",
        )

        print("Safety pause during generation: PASSED")

        # CHECK 6: Reject completion of paused sessions.

        try:

            engine_b.end_session(sid)

        except SessionStateError:

            pass

        else:

            raise AssertionError(
                "Paused session was incorrectly completed."
            )

        print("Paused session completion protection: PASSED")

        # CHECK 7: Delete the session across instances.

        require(
            manager_b.delete_session(sid),
            "Session deletion failed.",
        )

        try:

            manager_a.get_session(sid)

        except SessionNotFoundError:

            pass

        else:

            raise AssertionError(
                "Deleted session remains accessible."
            )

        print("Cross-instance session deletion: PASSED")

    finally:

        storage_a.delete(sid)

    print("\n" + "=" * 60)
    print("ALL REDIS APPLICATION CHECKS PASSED")
    print("=" * 60)

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
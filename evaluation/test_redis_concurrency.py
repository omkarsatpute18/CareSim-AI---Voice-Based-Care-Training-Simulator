"""Verify atomic concurrency protection against live Upstash Redis."""

from uuid import uuid4

from upstash_redis import Redis

from app.config import settings

from app.schemas import (
    SessionStatus,
    TrainingSession,
)

from app.session_storage import RedisSessionStorage


def require(condition: bool, message: str) -> None:
    """Raise an error if a verification check fails."""

    if not condition:
        raise AssertionError(message)


def main():

    print("=" * 60)
    print("CARESIM AI - LIVE REDIS CONCURRENCY TEST")
    print("=" * 60)

    if not settings.redis_rest_url.strip():
        raise ValueError("Redis URL is missing.")

    if not settings.redis_rest_token.strip():
        raise ValueError("Redis token is missing.")

    # Independent clients simulate separate serverless instances.

    client_a = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    client_b = Redis(
        url=settings.redis_rest_url,
        token=settings.redis_rest_token,
    )

    # Use an isolated namespace to avoid modifying
    # existing application sessions.

    prefix = f"caresim:concurrency-test:{uuid4()}:"

    storage_a = RedisSessionStorage(
        client=client_a,
        ttl_seconds=60,
        prefix=prefix,
    )

    storage_b = RedisSessionStorage(
        client=client_b,
        ttl_seconds=60,
        prefix=prefix,
    )

    session = TrainingSession()

    session_id = session.session_id

    try:

        # CHECK 1: Create the initial session.

        storage_a.save(session)

        initial = storage_b.get(session_id)

        require(
            initial is not None,
            "Initial session could not be retrieved.",
        )

        require(
            initial.revision == 0,
            "Initial revision must be zero.",
        )

        require(
            initial.status == SessionStatus.ACTIVE,
            "Initial session must be active.",
        )

        print("Initial session creation: PASSED")

        # CHECK 2: Read independent snapshots.

        conversation_snapshot = storage_a.get(
            session_id
        )

        safety_snapshot = storage_b.get(
            session_id
        )

        require(
            conversation_snapshot is not None
            and safety_snapshot is not None,
            "Session snapshots are missing.",
        )

        require(
            conversation_snapshot.revision == 0
            and safety_snapshot.revision == 0,
            "Snapshots must start at revision zero.",
        )

        print("Independent session snapshots: PASSED")

        # CHECK 3: Save a safety pause first.

        safety_snapshot.status = SessionStatus.PAUSED

        safety_snapshot.revision = 1

        paused = storage_b.compare_and_set(
            safety_snapshot,
            expected_revision=0,
        )

        require(
            paused,
            "Atomic safety pause failed.",
        )

        print("Atomic pause operation: PASSED")

        # CHECK 4: Attempt to save an outdated
        # conversation snapshot.

        conversation_snapshot.turn_count = 1

        conversation_snapshot.revision = 1

        stale_update = storage_a.compare_and_set(
            conversation_snapshot,
            expected_revision=0,
        )

        require(
            not stale_update,
            "Outdated conversation update was accepted.",
        )

        print("Stale conversation rejection: PASSED")

        # CHECK 5: Verify that the safety state
        # was not overwritten.

        stored = storage_a.get(session_id)

        require(
            stored is not None,
            "Stored session is missing.",
        )

        require(
            stored.status == SessionStatus.PAUSED,
            "Safety pause was overwritten.",
        )

        require(
            stored.revision == 1,
            "Unexpected session revision.",
        )

        require(
            stored.turn_count == 0,
            "Outdated conversation changed turn count.",
        )

        print("Safety status preservation: PASSED")

        # CHECK 6: Delete the session and verify that
        # an outdated request cannot recreate it.

        deleted = storage_b.delete(session_id)

        require(
            deleted,
            "Session deletion failed.",
        )

        stored.revision = 2

        recreated = storage_a.compare_and_set(
            stored,
            expected_revision=1,
        )

        require(
            not recreated,
            "Deleted session was recreated.",
        )

        require(
            storage_b.get(session_id) is None,
            "Deleted session still exists.",
        )

        print("Deleted session protection: PASSED")

    finally:

        # Always remove temporary test data.

        storage_a.delete(session_id)

    print("\n" + "=" * 60)
    print("ALL REDIS CONCURRENCY CHECKS PASSED")
    print("=" * 60)

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
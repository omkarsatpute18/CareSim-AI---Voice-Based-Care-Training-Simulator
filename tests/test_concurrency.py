"""Tests for atomic session updates and concurrency protection."""

import unittest

from unittest.mock import MagicMock

from app.schemas import (
    SessionStatus,
    TrainingSession,
)

from app.session_storage import (
    COMPARE_AND_SET_SCRIPT,
    MemorySessionStorage,
    RedisSessionStorage,
)


class TestMemoryConcurrency(unittest.TestCase):
    """Verify revision-based concurrency protection in memory."""

    def setUp(self):

        self.storage = MemorySessionStorage()

        self.session = TrainingSession()

        self.storage.save(self.session)

        self.sid = self.session.session_id

    def test_initial_revision(self):

        session = self.storage.get(self.sid)

        self.assertEqual(session.revision, 0)

    def test_successful_atomic_update(self):

        session = self.storage.get(self.sid)

        session.resident_state.trust = 60
        session.revision = 1

        result = self.storage.compare_and_set(
            session,
            expected_revision=0,
        )

        self.assertTrue(result)

        stored = self.storage.get(self.sid)

        self.assertEqual(stored.revision, 1)
        self.assertEqual(stored.resident_state.trust, 60)

    def test_stale_update_rejected(self):

        first = self.storage.get(self.sid)
        second = self.storage.get(self.sid)

        first.resident_state.trust = 70
        first.revision = 1

        second.resident_state.trust = 20
        second.revision = 1

        self.assertTrue(
            self.storage.compare_and_set(
                first,
                expected_revision=0,
            )
        )

        self.assertFalse(
            self.storage.compare_and_set(
                second,
                expected_revision=0,
            )
        )

        stored = self.storage.get(self.sid)

        self.assertEqual(stored.revision, 1)
        self.assertEqual(stored.resident_state.trust, 70)

    def test_safety_pause_preserved(self):

        conversation = self.storage.get(self.sid)
        safety = self.storage.get(self.sid)

        safety.status = SessionStatus.PAUSED
        safety.revision = 1

        self.assertTrue(
            self.storage.compare_and_set(
                safety,
                expected_revision=0,
            )
        )

        conversation.turn_count = 1
        conversation.revision = 1

        self.assertFalse(
            self.storage.compare_and_set(
                conversation,
                expected_revision=0,
            )
        )

        stored = self.storage.get(self.sid)

        self.assertEqual(
            stored.status,
            SessionStatus.PAUSED,
        )

        self.assertEqual(stored.turn_count, 0)
        self.assertEqual(stored.revision, 1)

    def test_deleted_session_not_recreated(self):

        session = self.storage.get(self.sid)

        self.assertTrue(
            self.storage.delete(self.sid)
        )

        session.revision = 1

        self.assertFalse(
            self.storage.compare_and_set(
                session,
                expected_revision=0,
            )
        )

        self.assertIsNone(
            self.storage.get(self.sid)
        )

    def test_invalid_revision_increment(self):

        session = self.storage.get(self.sid)

        session.revision = 5

        self.assertFalse(
            self.storage.compare_and_set(
                session,
                expected_revision=0,
            )
        )

        stored = self.storage.get(self.sid)

        self.assertEqual(stored.revision, 0)


class TestRedisConcurrency(unittest.TestCase):
    """Verify the Redis atomic-update interface."""

    def setUp(self):

        self.client = MagicMock()

        self.storage = RedisSessionStorage(
            client=self.client,
            ttl_seconds=1800,
        )

        self.session = TrainingSession()

        self.session.revision = 1

    def test_successful_atomic_update(self):

        self.client.eval.return_value = 1

        result = self.storage.compare_and_set(
            self.session,
            expected_revision=0,
        )

        self.assertTrue(result)

        self.client.eval.assert_called_once_with(
            COMPARE_AND_SET_SCRIPT,
            keys=[
                f"caresim:session:{self.session.session_id}"
            ],
            args=[
                "0",
                self.session.model_dump_json(),
                "1800",
            ],
        )

    def test_stale_update_rejected(self):

        self.client.eval.return_value = 0

        result = self.storage.compare_and_set(
            self.session,
            expected_revision=0,
        )

        self.assertFalse(result)

        self.client.eval.assert_called_once()

    def test_invalid_revision_skips_redis(self):

        self.session.revision = 5

        result = self.storage.compare_and_set(
            self.session,
            expected_revision=0,
        )

        self.assertFalse(result)

        self.client.eval.assert_not_called()


if __name__ == "__main__":

    unittest.main()
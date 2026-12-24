"""Unit tests for session storage backends."""

import unittest

from unittest.mock import MagicMock

from app.schemas import (
    TrainingSession,
    SessionStatus,
    ConversationMessage,
    MessageRole,
)

from app.session_storage import (
    MemorySessionStorage,
    RedisSessionStorage,
)


class TestMemorySessionStorage(unittest.TestCase):

    def setUp(self):
        self.storage = MemorySessionStorage()
        self.session = TrainingSession()

    def test_save_and_retrieve(self):
        self.storage.save(self.session)

        retrieved = self.storage.get(
            self.session.session_id
        )

        self.assertEqual(retrieved, self.session)

    def test_missing_session(self):
        self.assertIsNone(
            self.storage.get("missing-session")
        )

    def test_delete_session(self):
        self.storage.save(self.session)

        self.assertTrue(
            self.storage.delete(self.session.session_id)
        )

        self.assertIsNone(
            self.storage.get(self.session.session_id)
        )

    def test_isolated_session_copy(self):
        self.storage.save(self.session)

        retrieved = self.storage.get(
            self.session.session_id
        )

        retrieved.status = SessionStatus.PAUSED

        original = self.storage.get(
            self.session.session_id
        )

        self.assertEqual(
            original.status,
            SessionStatus.ACTIVE,
        )


class TestRedisSessionStorage(unittest.TestCase):

    def setUp(self):
        self.client = MagicMock()

        self.storage = RedisSessionStorage(
            client=self.client,
            ttl_seconds=1800,
        )

        self.session = TrainingSession()

    def test_save_with_expiration(self):
        self.storage.save(self.session)

        self.client.set.assert_called_once_with(
            f"caresim:session:{self.session.session_id}",
            self.session.model_dump_json(),
            ex=1800,
        )

    def test_restore_session(self):
        self.session.history.append(
            ConversationMessage(
                role=MessageRole.STUDENT,
                content="I will bring a blue towel.",
            )
        )

        self.session.resident_state.trust = 75
        self.session.turn_count = 1

        self.client.get.return_value = (
            self.session.model_dump_json()
        )

        restored = self.storage.get(
            self.session.session_id
        )

        self.assertEqual(restored, self.session)

    def test_restore_paused_session(self):
        self.session.status = SessionStatus.PAUSED

        self.client.get.return_value = (
            self.session.model_dump_json()
        )

        restored = self.storage.get(
            self.session.session_id
        )

        self.assertEqual(
            restored.status,
            SessionStatus.PAUSED,
        )

    def test_missing_session(self):
        self.client.get.return_value = None

        self.assertIsNone(
            self.storage.get("missing-session")
        )

    def test_delete_session(self):
        self.client.delete.return_value = 1

        self.assertTrue(
            self.storage.delete(self.session.session_id)
        )

    def test_invalid_ttl(self):
        with self.assertRaises(ValueError):
            RedisSessionStorage(
                client=self.client,
                ttl_seconds=0,
            )


if __name__ == "__main__":
    unittest.main()
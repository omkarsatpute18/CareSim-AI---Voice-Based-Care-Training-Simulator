"""Tests for session management and conversation memory."""

import unittest
from datetime import timedelta
from unittest.mock import patch

from app.config import settings
from app.schemas import SessionStatus
from app.session_manager import (
    SessionManager,
    SessionNotFoundError,
    SessionStateError,
)


class TestSessionMemory(unittest.TestCase):

    def setUp(self):
        self.manager = SessionManager()
        self.session = self.manager.create_session()
        self.sid = self.session.session_id

    def test_unique_sessions(self):
        second = self.manager.create_session()

        self.assertNotEqual(
            self.sid,
            second.session_id,
        )

    def test_initial_greeting(self):
        session = self.manager.get_session(self.sid)

        self.assertEqual(len(session.history), 1)

    def test_conversation_memory(self):
        self.manager.record_turn(
            self.sid,
            "I will bring you a warm towel.",
            "Thank you, that would be lovely.",
        )

        history = self.manager.get_llm_history(self.sid)

        self.assertEqual(len(history), 3)
        self.assertEqual(history[1]["role"], "user")
        self.assertIn("warm towel", history[1]["content"])

    def test_session_isolation(self):
        second = self.manager.create_session()

        self.manager.record_turn(
            self.sid,
            "Would you prefer a warm towel?",
            "Yes, please.",
        )

        stored_second = self.manager.get_session(
            second.session_id
        )

        self.assertEqual(len(stored_second.history), 1)

    def test_token_tracking(self):
        self.manager.record_turn(
            self.sid,
            "Good morning.",
            "Good morning.",
            input_tokens=450,
            output_tokens=282,
        )

        session = self.manager.get_session(self.sid)

        self.assertEqual(
            session.token_usage.total_tokens,
            732,
        )

    def test_pause_session(self):
        self.manager.pause_session(self.sid)

        session = self.manager.get_session(self.sid)

        self.assertEqual(
            session.status,
            SessionStatus.PAUSED,
        )

        with self.assertRaises(SessionStateError):
            self.manager.ensure_active(self.sid)

    def test_complete_session(self):
        self.manager.complete_session(self.sid)

        session = self.manager.get_session(self.sid)

        self.assertEqual(
            session.status,
            SessionStatus.COMPLETED,
        )

        with self.assertRaises(SessionStateError):
            self.manager.ensure_active(self.sid)

    def test_delete_session(self):
        self.assertTrue(
            self.manager.delete_session(self.sid)
        )

        with self.assertRaises(SessionNotFoundError):
            self.manager.get_session(self.sid)

    def test_expired_session(self):
        future_time = (
            self.session.updated_at
            + timedelta(
                seconds=settings.session_ttl_seconds + 1
            )
        )

        with patch.object(
            self.manager,
            "_now",
            return_value=future_time,
        ):
            with self.assertRaises(SessionNotFoundError):
                self.manager.get_session(self.sid)

    def test_turn_limit(self):
        with patch(
            "app.session_manager.settings"
        ) as mock_settings:

            mock_settings.session_ttl_seconds = (
                settings.session_ttl_seconds
            )
            mock_settings.max_session_turns = 1
            mock_settings.max_message_length = 2000

            self.manager.record_turn(
                self.sid,
                "Good morning.",
                "Good morning.",
            )

            with self.assertRaises(SessionStateError):
                self.manager.ensure_active(self.sid)


if __name__ == "__main__":
    unittest.main()
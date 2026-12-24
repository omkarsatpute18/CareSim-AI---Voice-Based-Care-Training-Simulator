"""Application-level concurrency tests for CareSim AI."""

import unittest

from unittest.mock import Mock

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

from app.session_storage import MemorySessionStorage


class TestApplicationConcurrency(unittest.TestCase):
    """Verify concurrent application operations."""

    def setUp(self):

        # Shared storage simulates independent
        # application instances accessing the same session.

        self.storage = MemorySessionStorage()

        self.manager_a = SessionManager(
            storage=self.storage
        )

        self.manager_b = SessionManager(
            storage=self.storage
        )

        self.client = Mock()

        self.client.generate.return_value = LLMResult(
            content="Thank you. That would be lovely.",
            input_tokens=450,
            output_tokens=100,
        )

        self.safety = Mock()

        self.safety.check.return_value = SafetyResult(
            triggered=False
        )

        self.engine = ConversationEngine(
            manager=self.manager_a,
            client=self.client,
            safety=self.safety,
        )

        self.session = self.engine.start_session()

        self.sid = self.session.session_id

    def tearDown(self):

        self.manager_a.delete_session(self.sid)

    def test_revision_progression(self):

        initial = self.manager_a.get_session(self.sid)

        self.assertEqual(initial.revision, 0)

        self.engine.chat(
            self.sid,
            "Good morning Margaret.",
        )

        updated = self.manager_b.get_session(self.sid)

        self.assertEqual(updated.revision, 1)

        self.assertEqual(updated.turn_count, 1)

    def test_stale_session_save_rejected(self):

        stale = self.manager_a.get_session(self.sid)

        latest = self.manager_b.get_session(self.sid)

        latest.resident_state.trust = 75

        self.manager_b.save_session(latest)

        stale.resident_state.trust = 20

        with self.assertRaises(SessionConflictError):

            self.manager_a.save_session(stale)

        stored = self.manager_a.get_session(self.sid)

        self.assertEqual(stored.resident_state.trust, 75)

        self.assertEqual(stored.revision, 1)

    def test_pause_during_llm_generation(self):

        def generate_after_pause(messages):

            self.manager_b.pause_session(self.sid)

            return LLMResult(
                content="Thank you.",
                input_tokens=450,
                output_tokens=100,
            )

        self.client.generate.side_effect = (
            generate_after_pause
        )

        with self.assertRaises(SessionStateError):

            self.engine.chat(
                self.sid,
                "Good morning Margaret.",
            )

        stored = self.manager_a.get_session(self.sid)

        self.assertEqual(
            stored.status,
            SessionStatus.PAUSED,
        )

        self.assertEqual(stored.turn_count, 0)

        self.assertEqual(stored.revision, 1)

        self.assertEqual(len(stored.history), 1)

    def test_competing_conversation_update(self):

        def generate_after_competing_turn(messages):

            self.manager_b.record_turn(
                session_id=self.sid,
                student_message="Would you prefer to wait?",
                margaret_reply="Yes, please.",
                expected_revision=0,
            )

            return LLMResult(
                content="Thank you.",
                input_tokens=450,
                output_tokens=100,
            )

        self.client.generate.side_effect = (
            generate_after_competing_turn
        )

        with self.assertRaises(SessionConflictError):

            self.engine.chat(
                self.sid,
                "Good morning Margaret.",
            )

        stored = self.manager_a.get_session(self.sid)

        self.assertEqual(stored.turn_count, 1)

        self.assertEqual(stored.revision, 1)

        self.assertEqual(
            stored.history[-1].content,
            "Yes, please.",
        )

    def test_delete_during_llm_generation(self):

        def generate_after_deletion(messages):

            self.manager_b.delete_session(self.sid)

            return LLMResult(
                content="Thank you.",
                input_tokens=450,
                output_tokens=100,
            )

        self.client.generate.side_effect = (
            generate_after_deletion
        )

        with self.assertRaises(SessionNotFoundError):

            self.engine.chat(
                self.sid,
                "Good morning Margaret.",
            )

        self.assertIsNone(
            self.storage.get(self.sid)
        )

    def test_completion_during_llm_generation(self):

        def generate_after_completion(messages):

            self.manager_b.complete_session(self.sid)

            return LLMResult(
                content="Thank you.",
                input_tokens=450,
                output_tokens=100,
            )

        self.client.generate.side_effect = (
            generate_after_completion
        )

        with self.assertRaises(SessionStateError):

            self.engine.chat(
                self.sid,
                "Good morning Margaret.",
            )

        stored = self.manager_a.get_session(self.sid)

        self.assertEqual(
            stored.status,
            SessionStatus.COMPLETED,
        )

        self.assertEqual(stored.turn_count, 0)

    def test_paused_session_cannot_be_completed(self):

        self.manager_b.pause_session(self.sid)

        with self.assertRaises(SessionStateError):

            self.manager_a.complete_session(self.sid)

        stored = self.manager_a.get_session(self.sid)

        self.assertEqual(
            stored.status,
            SessionStatus.PAUSED,
        )

    def test_repeated_pause_is_idempotent(self):

        first = self.manager_a.pause_session(self.sid)

        second = self.manager_b.pause_session(self.sid)

        self.assertEqual(
            first.revision,
            second.revision,
        )

        self.assertEqual(
            second.status,
            SessionStatus.PAUSED,
        )

    def test_repeated_completion_is_idempotent(self):

        first = self.manager_a.complete_session(self.sid)

        second = self.manager_b.complete_session(self.sid)

        self.assertEqual(
            first.revision,
            second.revision,
        )

        self.assertEqual(
            second.status,
            SessionStatus.COMPLETED,
        )

    def test_stale_completed_session_save_rejected(self):

        self.manager_a.complete_session(self.sid)

        first = self.manager_a.get_session(self.sid)

        second = self.manager_b.get_session(self.sid)

        first.token_usage.input_tokens += 100

        self.manager_a.save_session(first)

        second.token_usage.input_tokens += 200

        with self.assertRaises(SessionConflictError):

            self.manager_b.save_session(second)

        stored = self.manager_a.get_session(self.sid)

        self.assertEqual(
            stored.token_usage.input_tokens,
            100,
        )


if __name__ == "__main__":

    unittest.main()
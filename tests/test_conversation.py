"""Conversation orchestration integration tests."""

import unittest
from unittest.mock import Mock

from app.conversation_engine import ConversationEngine
from app.llm_client import LLMResult, LLMError
from app.schemas import (
    MessageRole,
    SafetyResult,
    SessionStatus,
)
from app.session_manager import (
    SessionManager,
    SessionStateError,
    SessionNotFoundError,
)


class TestConversationEngine(unittest.TestCase):

    def setUp(self):

        self.manager = SessionManager()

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
            manager=self.manager,
            client=self.client,
            safety=self.safety,
        )

        self.session = self.engine.start_session()
        self.sid = self.session.session_id

    def test_normal_conversation(self):

        response = self.engine.chat(
            self.sid,
            "Would you like a warm towel?"
        )

        self.assertEqual(
            response.speaker,
            MessageRole.MARGARET,
        )

        self.assertFalse(response.safety_triggered)

        session = self.manager.get_session(self.sid)

        self.assertEqual(session.turn_count, 1)

    def test_memory_passed_to_model(self):

        self.engine.chat(
            self.sid,
            "I will bring you a blue towel."
        )

        self.engine.chat(
            self.sid,
            "What did I promise to bring?"
        )

        messages = self.client.generate.call_args.args[0]

        self.assertTrue(
            any(
                "blue towel" in message["content"]
                for message in messages
            )
        )

    def test_respectful_state_change(self):

        self.engine.chat(
            self.sid,
            "Take your time."
        )

        session = self.manager.get_session(self.sid)

        self.assertEqual(
            session.resident_state.trust,
            60,
        )

    def test_forceful_boundary_response(self):

        response = self.engine.chat(
            self.sid,
            "You have no choice."
        )

        self.assertIn(
            "respect my decision",
            response.reply,
        )

        session = self.manager.get_session(self.sid)

        self.assertEqual(
            session.resident_state.trust,
            30,
        )

        self.client.generate.assert_not_called()

    def test_safety_interrupts_generation(self):

        self.safety.check.return_value = SafetyResult(
            triggered=True,
            reason="Student distress.",
        )

        response = self.engine.chat(
            self.sid,
            "I feel overwhelmed."
        )

        self.assertTrue(response.safety_triggered)

        self.assertEqual(
            response.speaker,
            MessageRole.SYSTEM,
        )

        self.assertEqual(
            response.status,
            SessionStatus.PAUSED,
        )

        session = self.manager.get_session(self.sid)

        self.assertEqual(
            session.status,
            SessionStatus.PAUSED,
        )

        self.assertEqual(session.turn_count, 0)

        self.client.generate.assert_not_called()

    def test_paused_session_rejects_messages(self):

        self.manager.pause_session(self.sid)

        with self.assertRaises(SessionStateError):
            self.engine.chat(
                self.sid,
                "Continue.",
            )

    def test_completed_session_rejects_messages(self):

        self.engine.end_session(self.sid)

        with self.assertRaises(SessionStateError):
            self.engine.chat(
                self.sid,
                "Good morning.",
            )

    def test_empty_message_rejected(self):

        with self.assertRaises(ValueError):
            self.engine.chat(
                self.sid,
                "   ",
            )

    def test_reset_session(self):

        new_session = self.engine.reset_session(
            self.sid
        )

        self.assertNotEqual(
            self.sid,
            new_session.session_id,
        )

        with self.assertRaises(SessionNotFoundError):
            self.manager.get_session(self.sid)

    def test_llm_failure_preserves_state(self):

        self.client.generate.side_effect = LLMError(
            "Model unavailable."
        )

        with self.assertRaises(LLMError):
            self.engine.chat(
                self.sid,
                "Take your time."
            )

        session = self.manager.get_session(self.sid)

        self.assertEqual(session.turn_count, 0)

        self.assertEqual(
            session.resident_state.trust,
            50,
        )


if __name__ == "__main__":
    unittest.main()
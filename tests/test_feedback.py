"""Unit tests for educational feedback generation."""

import json
import unittest

from unittest.mock import Mock

from app.feedback_engine import (
    FeedbackEngine,
    FeedbackError,
)

from app.llm_client import LLMResult, LLMError
from app.session_manager import SessionManager


class TestFeedbackEngine(unittest.TestCase):

    def setUp(self):

        self.manager = SessionManager()
        self.session = self.manager.create_session()

        self.client = Mock()
        self.engine = FeedbackEngine(self.client)

        self.manager.record_turn(
            self.session.session_id,
            "Would you prefer to wait until later?",
            "Yes, I would prefer that.",
        )

        self.manager.complete_session(
            self.session.session_id
        )

        self.valid_feedback = {
            "communication": {
                "score": 4,
                "feedback": "Patient and respectful language.",
            },
            "consent": {
                "score": 5,
                "feedback": "Offered Margaret a choice.",
            },
            "dignity": {
                "score": 4,
                "feedback": "Respected her independence.",
            },
            "strengths": [
                "Offered a choice."
            ],
            "improvements": [
                "Explore Margaret's concerns further."
            ],
            "summary": (
                "The student demonstrated respectful "
                "communication."
            ),
        }

        self.set_model_response(self.valid_feedback)

    def set_model_response(self, data):

        self.client.generate.return_value = LLMResult(
            content=json.dumps(data),
            input_tokens=500,
            output_tokens=200,
        )

    def test_valid_feedback(self):

        result = self.engine.generate(self.session)

        self.assertEqual(result.communication.score, 4)
        self.assertEqual(result.consent.score, 5)
        self.assertEqual(result.dignity.score, 4)

    def test_transcript_generation(self):

        transcript = self.engine.build_transcript(
            self.session
        )

        self.assertEqual(len(transcript), 3)

        self.assertEqual(
            transcript[1]["speaker"],
            "student",
        )

    def test_token_tracking(self):

        self.engine.generate(self.session)

        self.assertEqual(
            self.session.token_usage.total_tokens,
            700,
        )

    def test_invalid_json(self):

        self.client.generate.return_value = LLMResult(
            content="Invalid JSON",
            input_tokens=100,
            output_tokens=10,
        )

        with self.assertRaises(FeedbackError):

            self.engine.generate(self.session)

    def test_invalid_score(self):

        self.valid_feedback["communication"]["score"] = 10

        self.set_model_response(self.valid_feedback)

        with self.assertRaises(FeedbackError):

            self.engine.generate(self.session)

    def test_missing_category(self):

        del self.valid_feedback["consent"]

        self.set_model_response(self.valid_feedback)

        with self.assertRaises(FeedbackError):

            self.engine.generate(self.session)

    def test_empty_session(self):

        session = self.manager.create_session()

        self.manager.complete_session(
            session.session_id
        )

        with self.assertRaises(FeedbackError):

            self.engine.generate(session)

        self.client.generate.assert_not_called()

    def test_active_session_rejected(self):

        session = self.manager.create_session()

        with self.assertRaises(FeedbackError):

            self.engine.generate(session)

        self.client.generate.assert_not_called()

    def test_paused_session_rejected(self):

        session = self.manager.create_session()

        self.manager.pause_session(
            session.session_id
        )

        with self.assertRaises(FeedbackError):

            self.engine.generate(session)

        self.client.generate.assert_not_called()

    def test_llm_failure(self):

        self.client.generate.side_effect = LLMError(
            "Model unavailable."
        )

        with self.assertRaises(FeedbackError):

            self.engine.generate(self.session)

    def test_disclaimer(self):

        result = self.engine.generate(self.session)

        self.assertIn(
            "Not a clinical competency assessment",
            result.disclaimer,
        )


if __name__ == "__main__":
    unittest.main()
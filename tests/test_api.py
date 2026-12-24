"""API integration tests for CareSim AI."""

import unittest

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import (
    ChatResponse,
    MessageRole,
    SessionStatus,
    SessionFeedback,
)
from app.session_manager import session_manager
from app.llm_client import LLMError
from app.feedback_engine import FeedbackError


class TestCareSimAPI(unittest.TestCase):

    def setUp(self):

        self.client = TestClient(app)
        self.session_ids = []

    def tearDown(self):

        for session_id in self.session_ids:

            session_manager.delete_session(session_id)

        self.client.close()

    def start_session(self):

        response = self.client.post(
            "/api/session/start"
        )

        self.assertEqual(response.status_code, 201)

        data = response.json()

        self.session_ids.append(data["session_id"])

        return data["session_id"]

    def record_sample_turn(self, session_id):

        session_manager.record_turn(
            session_id,
            "Would you prefer to wait?",
            "Yes, I would prefer that.",
        )

    def sample_feedback(self):

        return SessionFeedback.model_validate({
            "communication": {
                "score": 4,
                "feedback": "Patient communication.",
            },
            "consent": {
                "score": 5,
                "feedback": "Offered a choice.",
            },
            "dignity": {
                "score": 4,
                "feedback": "Respected autonomy.",
            },
            "strengths": [
                "Offered choices."
            ],
            "improvements": [
                "Explore concerns further."
            ],
            "summary": "Respectful communication.",
        })

    def test_health_endpoint(self):

        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "healthy",
        )

    def test_start_session(self):

        session_id = self.start_session()

        session = session_manager.get_session(
            session_id
        )

        self.assertEqual(
            session.status,
            SessionStatus.ACTIVE,
        )

        self.assertEqual(len(session.history), 1)

    def test_get_session(self):

        session_id = self.start_session()

        response = self.client.get(
            f"/api/session/{session_id}"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "active",
        )

    def test_missing_session(self):

        response = self.client.get(
            "/api/session/unknown-session"
        )

        self.assertEqual(response.status_code, 404)

    def test_chat_endpoint(self):

        session_id = self.start_session()

        mock_response = ChatResponse(
            session_id=session_id,
            reply="Thank you for understanding.",
            status=SessionStatus.ACTIVE,
            speaker=MessageRole.MARGARET,
        )

        with patch(
            "app.main.conversation_engine.chat",
            return_value=mock_response,
        ):

            response = self.client.post(
                "/api/chat",
                json={
                    "session_id": session_id,
                    "message": "We can wait.",
                },
            )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["speaker"],
            "margaret",
        )

    def test_empty_chat_message(self):

        session_id = self.start_session()

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": session_id,
                "message": "",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_oversized_chat_message(self):

        session_id = self.start_session()

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": session_id,
                "message": "a" * 2001,
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_chat_missing_session(self):

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": "missing-session",
                "message": "Good morning.",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_llm_service_failure(self):

        session_id = self.start_session()

        with patch(
            "app.main.conversation_engine.chat",
            side_effect=LLMError("Model unavailable."),
        ):

            response = self.client.post(
                "/api/chat",
                json={
                    "session_id": session_id,
                    "message": "Good morning.",
                },
            )

        self.assertEqual(response.status_code, 503)

    def test_stop_session(self):

        session_id = self.start_session()

        response = self.client.post(
            f"/api/session/{session_id}/stop"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "paused",
        )

        self.assertTrue(
            response.json()["safety_triggered"]
        )

    def test_paused_session_rejects_chat(self):

        session_id = self.start_session()

        self.client.post(
            f"/api/session/{session_id}/stop"
        )

        response = self.client.post(
            "/api/chat",
            json={
                "session_id": session_id,
                "message": "Continue.",
            },
        )

        self.assertEqual(response.status_code, 409)

    def test_paused_session_rejects_feedback(self):

        session_id = self.start_session()

        self.record_sample_turn(session_id)

        self.client.post(
            f"/api/session/{session_id}/stop"
        )

        with patch(
            "app.main.feedback_engine.generate"
        ) as mock_feedback:

            response = self.client.post(
                f"/api/session/{session_id}/end"
            )

            mock_feedback.assert_not_called()

        self.assertEqual(response.status_code, 409)

    def test_end_empty_session(self):

        session_id = self.start_session()

        response = self.client.post(
            f"/api/session/{session_id}/end"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "completed",
        )

        self.assertIsNone(
            response.json()["feedback"]
        )

    def test_end_session_with_feedback(self):

        session_id = self.start_session()

        self.record_sample_turn(session_id)

        with patch(
            "app.main.feedback_engine.generate",
            return_value=self.sample_feedback(),
        ):

            response = self.client.post(
                f"/api/session/{session_id}/end"
            )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["feedback"]["consent"]["score"],
            5,
        )

    def test_feedback_caching(self):

        session_id = self.start_session()

        self.record_sample_turn(session_id)

        with patch(
            "app.main.feedback_engine.generate",
            return_value=self.sample_feedback(),
        ) as mock_feedback:

            first = self.client.post(
                f"/api/session/{session_id}/end"
            )

            second = self.client.post(
                f"/api/session/{session_id}/end"
            )

            mock_feedback.assert_called_once()

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            first.json()["feedback"],
            second.json()["feedback"],
        )

    def test_feedback_failure(self):

        session_id = self.start_session()

        self.record_sample_turn(session_id)

        with patch(
            "app.main.feedback_engine.generate",
            side_effect=FeedbackError(
                "Feedback unavailable."
            ),
        ):

            response = self.client.post(
                f"/api/session/{session_id}/end"
            )

        self.assertEqual(response.status_code, 503)

        session = session_manager.get_session(
            session_id
        )

        self.assertEqual(
            session.status,
            SessionStatus.COMPLETED,
        )

    def test_reset_session(self):

        old_id = self.start_session()

        response = self.client.post(
            f"/api/session/{old_id}/reset"
        )

        self.assertEqual(response.status_code, 200)

        new_id = response.json()["session_id"]

        self.session_ids.append(new_id)

        self.assertNotEqual(old_id, new_id)

        old_response = self.client.get(
            f"/api/session/{old_id}"
        )

        self.assertEqual(
            old_response.status_code,
            404,
        )

    def test_delete_session(self):

        session_id = self.start_session()

        response = self.client.delete(
            f"/api/session/{session_id}"
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.json()["deleted"]
        )

        response = self.client.get(
            f"/api/session/{session_id}"
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
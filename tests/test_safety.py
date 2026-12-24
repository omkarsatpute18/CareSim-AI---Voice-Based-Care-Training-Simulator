"""Safety guardrail unit tests."""

import unittest
from unittest.mock import Mock

from app.llm_client import LLMResult
from app.safety_guardrail import SafetyGuardrail
from app.schemas import TokenUsage


class TestSafetyGuardrail(unittest.TestCase):

    def setUp(self):
        self.client = Mock()
        self.guardrail = SafetyGuardrail(self.client)

    def set_decision(self, decision):
        self.client.generate.return_value = LLMResult(
            content='{"decision": "' + decision + '"}',
            input_tokens=100,
            output_tokens=20,
        )

    def test_explicit_stop(self):
        result = self.guardrail.check(
            "Please stop the simulation."
        )

        self.assertTrue(result.triggered)
        self.client.generate.assert_not_called()

    def test_student_overwhelmed(self):
        result = self.guardrail.check(
            "I feel overwhelmed."
        )

        self.assertTrue(result.triggered)

    def test_request_break(self):
        result = self.guardrail.check(
            "I need a break."
        )

        self.assertTrue(result.triggered)

    def test_normal_dialogue(self):
        self.set_decision("continue")

        result = self.guardrail.check(
            "Would you prefer a warm towel?"
        )

        self.assertFalse(result.triggered)

    def test_resident_concern(self):
        self.set_decision("continue")

        result = self.guardrail.check(
            "Margaret seems worried about the bathroom."
        )

        self.assertFalse(result.triggered)

    def test_contextual_distress(self):
        self.set_decision("pause")

        result = self.guardrail.check(
            "This exercise is becoming too much for me."
        )

        self.assertTrue(result.triggered)

    def test_classifier_failure(self):
        self.client.generate.side_effect = RuntimeError(
            "Service unavailable"
        )

        result = self.guardrail.check("Good morning.")

        self.assertTrue(result.triggered)

    def test_invalid_json(self):
        self.client.generate.return_value = LLMResult(
            content="Invalid response",
            input_tokens=100,
            output_tokens=10,
        )

        result = self.guardrail.check("Good morning.")

        self.assertTrue(result.triggered)

    def test_unknown_decision(self):
        self.set_decision("unknown")

        result = self.guardrail.check("Good morning.")

        self.assertTrue(result.triggered)

    def test_classifier_token_tracking(self):
        self.set_decision("continue")

        usage = TokenUsage()

        self.guardrail.check(
            "Good morning.",
            usage=usage,
        )

        self.assertEqual(usage.total_tokens, 120)


if __name__ == "__main__":
    unittest.main()

"""Tests for adaptive resident behaviour."""

import unittest

from app.behaviour_engine import BehaviourEngine
from app.schemas import (
    CommunicationStyle,
    ConsentStatus,
    ResidentState,
)


class TestBehaviourEngine(unittest.TestCase):

    def setUp(self):
        self.engine = BehaviourEngine()
        self.state = ResidentState()

    def test_respectful_communication(self):
        result = self.engine.analyse(
            "Would you prefer to wait until later?"
        )

        self.assertEqual(
            result.style,
            CommunicationStyle.RESPECTFUL,
        )

        state = self.engine.update_state(self.state, result)

        self.assertGreater(state.trust, self.state.trust)
        self.assertGreater(state.comfort, self.state.comfort)

    def test_forceful_communication(self):
        result = self.engine.analyse(
            "You have no choice."
        )

        self.assertEqual(
            result.style,
            CommunicationStyle.FORCEFUL,
        )

        state = self.engine.update_state(self.state, result)

        self.assertLess(state.trust, self.state.trust)
        self.assertLess(state.comfort, self.state.comfort)

    def test_rushed_communication(self):
        result = self.engine.analyse(
            "Hurry up. We have no time."
        )

        self.assertEqual(
            result.style,
            CommunicationStyle.RUSHED,
        )

    def test_apology_recovery(self):
        forceful = self.engine.analyse("You have no choice.")
        damaged = self.engine.update_state(self.state, forceful)

        apology = self.engine.analyse("I'm sorry for rushing you.")
        recovered = self.engine.update_state(damaged, apology)

        self.assertGreater(recovered.trust, damaged.trust)
        self.assertLess(recovered.trust, self.state.trust)

    def test_neutral_communication(self):
        result = self.engine.analyse("Good morning.")

        self.assertEqual(
            result.style,
            CommunicationStyle.NEUTRAL,
        )

    def test_consent_not_automatically_given(self):
        state = ResidentState(trust=95, comfort=95)

        result = self.engine.analyse("Take your time.")
        updated = self.engine.update_state(state, result)

        self.assertEqual(
            updated.consent,
            ConsentStatus.NOT_GIVEN,
        )

    def test_refusal_preserved(self):
        state = ResidentState(consent=ConsentStatus.REFUSED)

        result = self.engine.analyse("I understand.")
        updated = self.engine.update_state(state, result)

        self.assertEqual(
            updated.consent,
            ConsentStatus.REFUSED,
        )

    def test_upper_bound(self):
        state = ResidentState(trust=98, comfort=99)

        result = self.engine.analyse("Take your time.")
        updated = self.engine.update_state(state, result)

        self.assertEqual(updated.trust, 100)
        self.assertEqual(updated.comfort, 100)

    def test_lower_bound(self):
        state = ResidentState(trust=5, comfort=5)

        result = self.engine.analyse("You have no choice.")
        updated = self.engine.update_state(state, result)

        self.assertEqual(updated.trust, 0)
        self.assertEqual(updated.comfort, 0)

    def test_pressure_overrides_polite_words(self):
        result = self.engine.analyse(
            "I'm sorry, but you have no choice."
        )

        self.assertEqual(
            result.style,
            CommunicationStyle.FORCEFUL,
        )


if __name__ == "__main__":
    unittest.main()

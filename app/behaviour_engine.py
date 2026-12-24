"""Explainable adaptive behaviour baseline for CareSim AI."""

import re

from app.schemas import (
    BehaviourResult,
    CommunicationStyle,
    ResidentState,
)


class BehaviourEngine:

    FORCEFUL_PATTERNS = (
        r"\bno choice\b",
        r"\byou must\b",
        r"\byou have to\b",
        r"\bi don't care\b",
        r"\bstop complaining\b",
        r"\bwhether you like it or not\b",
    )

    RUSHED_PATTERNS = (
        r"\bhurry up\b",
        r"\bquickly\b",
        r"\bno time\b",
        r"\bwe are late\b",
        r"\bstop wasting time\b",
        r"\bcome on,? now\b",
    )

    APOLOGY_PATTERNS = (
        r"\bi am sorry\b",
        r"\bi'm sorry\b",
        r"\bi apologize\b",
        r"\bi apologise\b",
        r"\bsorry for rushing\b",
    )

    RESPECTFUL_PATTERNS = (
        r"\bwould you like\b",
        r"\bwould you prefer\b",
        r"\btake your time\b",
        r"\bno rush\b",
        r"\bi understand\b",
        r"\bhow do you feel\b",
        r"\byour choice\b",
        r"\bwhen you are ready\b",
        r"\bwhen you're ready\b",
        r"\bwe can wait\b",
        r"\bmay i\b",
        r"\byou can say no\b",
        r"\byou don't have to\b",
        r"\brespect your decision\b",
    )

    def _matches(self, text, patterns):
        return any(
            re.search(pattern, text)
            for pattern in patterns
        )

    def analyse(self, message: str) -> BehaviourResult:

        text = message.lower().strip()
        text = text.replace("\u2019", "'")

        text = re.sub(r"\s+", " ", text)

        if self._matches(text, self.FORCEFUL_PATTERNS):
            return BehaviourResult(
                style=CommunicationStyle.FORCEFUL,
                trust_change=-20,
                comfort_change=-15,
                explanation="Potential pressure or coercion detected.",
            )

        if self._matches(text, self.RUSHED_PATTERNS):
            return BehaviourResult(
                style=CommunicationStyle.RUSHED,
                trust_change=-10,
                comfort_change=-12,
                explanation="Potential rushed communication detected.",
            )

        if self._matches(text, self.APOLOGY_PATTERNS):
            return BehaviourResult(
                style=CommunicationStyle.APOLOGETIC,
                trust_change=6,
                comfort_change=4,
                explanation="An apology or repair attempt detected.",
            )

        if self._matches(text, self.RESPECTFUL_PATTERNS):
            return BehaviourResult(
                style=CommunicationStyle.RESPECTFUL,
                trust_change=10,
                comfort_change=8,
                explanation="Patient or choice-based language detected.",
            )

        return BehaviourResult(
            style=CommunicationStyle.NEUTRAL,
            trust_change=0,
            comfort_change=0,
            explanation="No supported communication pattern detected.",
        )

    @staticmethod
    def _clamp(value: int) -> int:
        return max(0, min(100, value))

    def update_state(
        self,
        state: ResidentState,
        behaviour: BehaviourResult,
    ) -> ResidentState:

        trust = self._clamp(
            state.trust + behaviour.trust_change
        )

        comfort = self._clamp(
            state.comfort + behaviour.comfort_change
        )

        if behaviour.style == CommunicationStyle.FORCEFUL:
            emotional_state = "upset and defensive"

        elif behaviour.style == CommunicationStyle.RUSHED:
            emotional_state = "anxious and hesitant"

        elif trust < 30 or comfort < 25:
            emotional_state = "guarded"

        elif trust >= 75 and comfort >= 65:
            emotional_state = "relaxed"

        elif trust >= 55 and comfort >= 45:
            emotional_state = "more comfortable"

        else:
            emotional_state = "hesitant"

        return ResidentState(
            trust=trust,
            comfort=comfort,
            consent=state.consent,
            emotional_state=emotional_state,
        )


behaviour_engine = BehaviourEngine()

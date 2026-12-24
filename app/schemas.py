"""Validated data models for CareSim AI."""

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class CommunicationStyle(str, Enum):
    RESPECTFUL = "respectful"
    NEUTRAL = "neutral"
    RUSHED = "rushed"
    FORCEFUL = "forceful"
    APOLOGETIC = "apologetic"


class ConsentStatus(str, Enum):
    NOT_GIVEN = "not_given"
    UNCERTAIN = "uncertain"
    GIVEN = "given"
    REFUSED = "refused"


class MessageRole(str, Enum):
    STUDENT = "student"
    MARGARET = "margaret"
    SYSTEM = "system"


class ConversationMessage(BaseModel):
    role: MessageRole
    content: str = Field(min_length=1, max_length=4000)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ResidentState(BaseModel):
    trust: int = Field(default=50, ge=0, le=100)
    comfort: int = Field(default=40, ge=0, le=100)
    consent: ConsentStatus = ConsentStatus.NOT_GIVEN
    emotional_state: str = "hesitant"


class TokenUsage(BaseModel):
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class TrainingSession(BaseModel):
    session_id: str = Field(
        default_factory=lambda: str(uuid4())
    )
    status: SessionStatus = SessionStatus.ACTIVE
    history: list[ConversationMessage] = Field(
        default_factory=list
    )
    resident_state: ResidentState = Field(
        default_factory=ResidentState
    )
    token_usage: TokenUsage = Field(
        default_factory=TokenUsage
    )
    turn_count: int = Field(default=0, ge=0)
    revision: int = Field(default=0, ge=0)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    feedback: "SessionFeedback | None" = None


class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    status: SessionStatus
    speaker: MessageRole
    safety_triggered: bool = False


class SafetyResult(BaseModel):
    triggered: bool = False
    reason: str = ""


class BehaviourResult(BaseModel):
    style: CommunicationStyle
    trust_change: int = Field(ge=-100, le=100)
    comfort_change: int = Field(ge=-100, le=100)
    explanation: str = ""


class FeedbackCategory(BaseModel):
    score: int = Field(ge=1, le=5)
    feedback: str


class SessionFeedback(BaseModel):

    communication: FeedbackCategory
    consent: FeedbackCategory
    dignity: FeedbackCategory

    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)

    summary: str

    disclaimer: str = (
        "AI-generated formative feedback. "
        "Not a clinical competency assessment."
    )
    


TrainingSession.model_rebuild()
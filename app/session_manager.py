"""Persistent session management for CareSim AI."""

from datetime import datetime, timezone
from threading import RLock

from app.config import settings
from app.persona import INITIAL_GREETING
from app.schemas import (
    ConversationMessage,
    MessageRole,
    SessionStatus,
    TrainingSession,
)
from app.session_storage import (
    SessionStorage,
    MemorySessionStorage,
    create_session_storage,
)


class SessionNotFoundError(KeyError):
    """Session does not exist or has expired."""


class SessionStateError(RuntimeError):
    """Session cannot perform the requested operation."""


class SessionManager:

    def __init__(self, storage: SessionStorage | None = None):
        self.storage = (
            storage
            if storage is not None
            else MemorySessionStorage()
        )

        self._lock = RLock()

    def _now(self):
        return datetime.now(timezone.utc)

    def _is_expired(self, session):
        elapsed = (
            self._now() - session.updated_at
        ).total_seconds()

        return elapsed >= settings.session_ttl_seconds

    def create_session(self) -> TrainingSession:

        with self._lock:

            session = TrainingSession()

            session.history.append(
                ConversationMessage(
                    role=MessageRole.MARGARET,
                    content=INITIAL_GREETING,
                )
            )

            self.storage.save(session)

            return session

    def get_session(
        self,
        session_id: str,
    ) -> TrainingSession:

        with self._lock:

            session = self.storage.get(session_id)

            if session is None:
                raise SessionNotFoundError(
                    "Session not found."
                )

            if self._is_expired(session):

                self.storage.delete(session_id)

                raise SessionNotFoundError(
                    "Session expired."
                )

            return session

    def save_session(
        self,
        session: TrainingSession,
    ) -> TrainingSession:

        with self._lock:

            current = self.get_session(
                session.session_id
            )

            if current.status != session.status:
                raise SessionStateError(
                    "Session status has changed."
                )

            session.updated_at = self._now()

            self.storage.save(session)

            return session

    def ensure_active(
        self,
        session_id: str,
    ) -> TrainingSession:

        with self._lock:

            session = self.get_session(session_id)

            if session.status != SessionStatus.ACTIVE:
                raise SessionStateError(
                    "Session is not active."
                )

            if session.turn_count >= settings.max_session_turns:
                raise SessionStateError(
                    "Session turn limit reached."
                )

            return session

    def record_turn(
        self,
        session_id: str,
        student_message: str,
        margaret_reply: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        resident_state=None,
    ) -> TrainingSession:

        with self._lock:

            session = self.ensure_active(session_id)

            if not student_message.strip():
                raise ValueError(
                    "Student message cannot be empty."
                )

            if len(student_message) > settings.max_message_length:
                raise ValueError(
                    "Student message is too long."
                )

            if input_tokens < 0 or output_tokens < 0:
                raise ValueError(
                    "Token counts cannot be negative."
                )

            student = ConversationMessage(
                role=MessageRole.STUDENT,
                content=student_message.strip(),
            )

            margaret = ConversationMessage(
                role=MessageRole.MARGARET,
                content=margaret_reply.strip(),
            )

            session.history.extend(
                [student, margaret]
            )

            session.turn_count += 1

            session.token_usage.input_tokens += input_tokens
            session.token_usage.output_tokens += output_tokens

            if resident_state is not None:
                session.resident_state = resident_state

            session.updated_at = self._now()

            self.storage.save(session)

            return session

    def get_llm_history(
        self,
        session_id: str,
    ) -> list[dict[str, str]]:

        with self._lock:

            session = self.get_session(session_id)

            role_mapping = {
                MessageRole.STUDENT: "user",
                MessageRole.MARGARET: "assistant",
            }

            return [
                {
                    "role": role_mapping[message.role],
                    "content": message.content,
                }
                for message in session.history
                if message.role in role_mapping
            ]

    def pause_session(
        self,
        session_id: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
    ) -> TrainingSession:

        with self._lock:

            session = self.get_session(session_id)

            if session.status == SessionStatus.COMPLETED:
                raise SessionStateError(
                    "Session already completed."
                )

            session.status = SessionStatus.PAUSED

            session.token_usage.input_tokens += input_tokens
            session.token_usage.output_tokens += output_tokens

            session.updated_at = self._now()

            self.storage.save(session)

            return session

    def complete_session(
        self,
        session_id: str,
    ) -> TrainingSession:

        with self._lock:

            session = self.get_session(session_id)

            if session.status == SessionStatus.PAUSED:
                raise SessionStateError(
                    "Paused sessions cannot be completed."
                )

            session.status = SessionStatus.COMPLETED

            session.updated_at = self._now()

            self.storage.save(session)

            return session

    def delete_session(
        self,
        session_id: str,
    ) -> bool:

        with self._lock:

            return self.storage.delete(session_id)


session_manager = SessionManager(
    storage=create_session_storage()
)
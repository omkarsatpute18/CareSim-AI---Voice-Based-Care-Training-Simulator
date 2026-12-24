"""Persistent and concurrency-safe session management for CareSim AI."""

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


class SessionConflictError(SessionStateError):
    """Session was modified by another request."""


class SessionManager:
    """Manage session lifecycle and atomic state transitions."""

    MAX_UPDATE_ATTEMPTS = 3

    def __init__(
        self,
        storage: SessionStorage | None = None,
    ):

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

    def _commit(
        self,
        session: TrainingSession,
        expected_revision: int,
    ) -> TrainingSession:
        """Persist an existing session using an atomic update."""

        if session.revision != expected_revision:

            raise SessionConflictError(
                "Session revision has changed."
            )

        updated = session.model_copy(deep=True)

        updated.revision = expected_revision + 1

        updated.updated_at = self._now()

        success = self.storage.compare_and_set(
            updated,
            expected_revision=expected_revision,
        )

        if not success:

            current = self.storage.get(
                session.session_id
            )

            if current is None:

                raise SessionNotFoundError(
                    "Session not found or expired."
                )

            raise SessionConflictError(
                "Session was modified by another request. "
                "Please refresh the session state."
            )

        return updated

    def create_session(self) -> TrainingSession:
        """Create a new training session."""

        with self._lock:

            session = TrainingSession()

            session.history.append(
                ConversationMessage(
                    role=MessageRole.MARGARET,
                    content=INITIAL_GREETING,
                )
            )

            # Unconditional save is used only for creation.
            # Existing sessions must use atomic updates.

            self.storage.save(session)

            return session

    def get_session(
        self,
        session_id: str,
    ) -> TrainingSession:
        """Retrieve the latest available session snapshot."""

        with self._lock:

            session = self.storage.get(session_id)

            if session is None:

                raise SessionNotFoundError(
                    "Session not found."
                )

            if self._is_expired(session):

                # Redis handles physical expiration using TTL.
                # Avoid deleting based on a potentially stale read.

                raise SessionNotFoundError(
                    "Session expired."
                )

            return session

    def save_session(
        self,
        session: TrainingSession,
    ) -> TrainingSession:
        """Save an existing session without overwriting newer data."""

        with self._lock:

            current = self.get_session(
                session.session_id
            )

            if current.status != session.status:

                raise SessionStateError(
                    "Session status has changed."
                )

            if current.revision != session.revision:

                raise SessionConflictError(
                    "Cannot save an outdated session."
                )

            return self._commit(
                session,
                expected_revision=session.revision,
            )

    def ensure_active(
        self,
        session_id: str,
    ) -> TrainingSession:
        """Validate whether a session can accept another turn."""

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
        expected_revision: int | None = None,
    ) -> TrainingSession:
        """Atomically persist a complete conversation turn."""

        with self._lock:

            session = self.ensure_active(session_id)

            if (
                expected_revision is not None
                and session.revision != expected_revision
            ):

                raise SessionConflictError(
                    "Conversation state has changed. "
                    "The outdated response was discarded."
                )

            if not student_message.strip():

                raise ValueError(
                    "Student message cannot be empty."
                )

            if len(student_message) > settings.max_message_length:

                raise ValueError(
                    "Student message is too long."
                )

            if not margaret_reply.strip():

                raise ValueError(
                    "Margaret's response cannot be empty."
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

                session.resident_state = (
                    resident_state.model_copy(deep=True)
                )

            return self._commit(
                session,
                expected_revision=session.revision,
            )

    @staticmethod
    def history_from_session(
        session: TrainingSession,
    ) -> list[dict[str, str]]:
        """Build model history from a consistent session snapshot."""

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

    def get_llm_history(
        self,
        session_id: str,
    ) -> list[dict[str, str]]:
        """Retrieve conversation history in model-compatible format."""

        with self._lock:

            session = self.get_session(session_id)

            return self.history_from_session(session)

    def pause_session(
        self,
        session_id: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
    ) -> TrainingSession:
        """Atomically pause a session with bounded conflict retries."""

        if input_tokens < 0 or output_tokens < 0:

            raise ValueError(
                "Token counts cannot be negative."
            )

        with self._lock:

            for _ in range(self.MAX_UPDATE_ATTEMPTS):

                session = self.get_session(session_id)

                if session.status == SessionStatus.COMPLETED:

                    raise SessionStateError(
                        "Session already completed."
                    )

                if session.status == SessionStatus.PAUSED:

                    return session

                session.status = SessionStatus.PAUSED

                session.token_usage.input_tokens += input_tokens

                session.token_usage.output_tokens += output_tokens

                try:

                    return self._commit(
                        session,
                        expected_revision=session.revision,
                    )

                except SessionConflictError:

                    # Another request changed the session.
                    # Retrieve the latest state and retry the pause.

                    continue

            raise SessionConflictError(
                "The session could not be paused because "
                "of concurrent updates. Please retry."
            )

    def complete_session(
        self,
        session_id: str,
    ) -> TrainingSession:
        """Complete an active session without reversing a safety pause."""

        with self._lock:

            session = self.get_session(session_id)

            if session.status == SessionStatus.PAUSED:

                raise SessionStateError(
                    "Paused sessions cannot be completed."
                )

            if session.status == SessionStatus.COMPLETED:

                return session

            session.status = SessionStatus.COMPLETED

            return self._commit(
                session,
                expected_revision=session.revision,
            )

    def delete_session(
        self,
        session_id: str,
    ) -> bool:
        """Delete the stored session."""

        with self._lock:

            return self.storage.delete(session_id)


session_manager = SessionManager(
    storage=create_session_storage()
)
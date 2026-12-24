"""Central conversation orchestration for CareSim AI."""

from app.behaviour_engine import BehaviourEngine
from app.config import settings
from app.llm_client import LLMClient, LLMError

from app.persona import (
    MARGARET_SYSTEM_PROMPT,
    TRAINER_REFERRAL_MESSAGE,
)

from app.safety_guardrail import SafetyGuardrail

from app.schemas import (
    ChatResponse,
    CommunicationStyle,
    MessageRole,
)

from app.session_manager import (
    session_manager,
    SessionConflictError,
    SessionNotFoundError,
)


class ConversationEngine:
    """Coordinate safety, behaviour, memory and LLM responses."""

    def __init__(
        self,
        manager=None,
        client=None,
        safety=None,
    ):

        self.manager = (
            manager
            if manager is not None
            else session_manager
        )

        self.client = client

        self.behaviour = BehaviourEngine()

        self.safety = (
            safety
            if safety is not None
            else SafetyGuardrail(client)
        )

    def start_session(self):
        """Create a new training session."""

        return self.manager.create_session()

    def build_messages(
        self,
        session_id,
        message,
        state,
        style,
        history=None,
    ):
        """Construct the model context from a consistent snapshot."""

        state_context = (
            "\n\nCURRENT SIMULATION STATE:\n"
            f"Emotional state: {state.emotional_state}\n"
            f"Trust: {state.trust}/100\n"
            f"Comfort: {state.comfort}/100\n"
            f"Consent status: {state.consent.value}\n"
            f"Communication style: {style.value}\n"
            "Use these values only as internal guidance.\n"
            "Never mention numerical scores to the student.\n"
            "Do not infer consent from trust or comfort.\n"
            "Interpret the full dialogue, not just the style label."
        )

        # Preserve compatibility with existing callers.
        # The chat method supplies a consistent history snapshot.

        if history is None:

            history = self.manager.get_llm_history(
                session_id
            )

        return [
            {
                "role": "system",
                "content": (
                    MARGARET_SYSTEM_PROMPT
                    + state_context
                ),
            },
            *history,
            {
                "role": "user",
                "content": message,
            },
        ]

    def chat(self, session_id, message):
        """Process a student message and atomically persist the turn."""

        message = message.strip()

        if not message:

            raise ValueError(
                "Message cannot be empty."
            )

        if len(message) > settings.max_message_length:

            raise ValueError(
                "Message is too long."
            )

        # STEP 1: Retrieve a consistent session snapshot.

        session = self.manager.ensure_active(
            session_id
        )

        expected_revision = session.revision

        history = self.manager.history_from_session(
            session
        )

        # STEP 2: Record initial token usage.

        initial_input_tokens = (
            session.token_usage.input_tokens
        )

        initial_output_tokens = (
            session.token_usage.output_tokens
        )

        # STEP 3: Perform safety classification before
        # generating a resident response.

        safety_result = self.safety.check(
            message,
            history,
            session.token_usage,
        )

        safety_input_tokens = (
            session.token_usage.input_tokens
            - initial_input_tokens
        )

        safety_output_tokens = (
            session.token_usage.output_tokens
            - initial_output_tokens
        )

        # STEP 4: Handle safety interruptions.

        if safety_result.triggered:

            paused_session = self.manager.pause_session(
                session_id,
                input_tokens=safety_input_tokens,
                output_tokens=safety_output_tokens,
            )

            if (
                safety_result.reason
                == "Safety classification unavailable."
            ):

                reply = (
                    "The simulation has been paused because "
                    "a safety check is unavailable. "
                    "Please inform your trainer before continuing."
                )

            else:

                reply = TRAINER_REFERRAL_MESSAGE

            return ChatResponse(
                session_id=session_id,
                reply=reply,
                status=paused_session.status,
                speaker=MessageRole.SYSTEM,
                safety_triggered=True,
            )

        # STEP 5: Check whether another request modified
        # the session during safety classification.

        current = self.manager.ensure_active(
            session_id
        )

        if current.revision != expected_revision:

            raise SessionConflictError(
                "Conversation state changed during safety "
                "classification. Please retry."
            )

        # STEP 6: Analyse communication behaviour.

        behaviour_result = self.behaviour.analyse(
            message
        )

        proposed_state = self.behaviour.update_state(
            session.resident_state.model_copy(deep=True),
            behaviour_result,
        )

        input_tokens = safety_input_tokens

        output_tokens = safety_output_tokens

        # STEP 7: Generate Margaret's response.

        if (
            behaviour_result.style
            == CommunicationStyle.FORCEFUL
        ):

            # Deterministic boundary-setting response.

            reply = (
                "No, I am not comfortable with that. "
                "Please respect my decision."
            )

        else:

            messages = self.build_messages(
                session_id=session_id,
                message=message,
                state=proposed_state,
                style=behaviour_result.style,
                history=history,
            )

            client = self.client or LLMClient()

            result = client.generate(messages)

            input_tokens += result.input_tokens

            output_tokens += result.output_tokens

            reply = result.content.strip()

            if not reply or len(reply) > 4000:

                raise LLMError(
                    "Invalid resident response."
                )

        # STEP 8: Atomically persist the completed turn.
        #
        # If another request paused, completed, deleted
        # or modified the session during LLM generation,
        # the outdated response must not be persisted.

        updated_session = self.manager.record_turn(
            session_id=session_id,
            student_message=message,
            margaret_reply=reply,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            resident_state=proposed_state,
            expected_revision=expected_revision,
        )

        # STEP 9: Return only successfully persisted responses.

        return ChatResponse(
            session_id=session_id,
            reply=reply,
            status=updated_session.status,
            speaker=MessageRole.MARGARET,
            safety_triggered=False,
        )

    def end_session(self, session_id):
        """Complete a session atomically."""

        return self.manager.complete_session(
            session_id
        )

    def reset_session(self, session_id):
        """Remove the previous session and create a new one."""

        self.manager.get_session(session_id)

        deleted = self.manager.delete_session(
            session_id
        )

        if not deleted:

            raise SessionNotFoundError(
                "Session not found or expired."
            )

        return self.start_session()


conversation_engine = ConversationEngine()
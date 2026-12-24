"""Central conversation orchestration for CareSim AI."""

from threading import RLock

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
from app.session_manager import session_manager


class ConversationEngine:

    def __init__(
        self,
        manager=None,
        client=None,
        safety=None,
    ):

        self.manager = manager or session_manager
        self.client = client
        self.behaviour = BehaviourEngine()
        self.safety = safety or SafetyGuardrail(client)

        self._lock = RLock()

    def start_session(self):

        return self.manager.create_session()

    def build_messages(
        self,
        session_id,
        message,
        state,
        style,
    ):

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

        return [
            {
                "role": "system",
                "content": (
                    MARGARET_SYSTEM_PROMPT
                    + state_context
                ),
            },
            *self.manager.get_llm_history(session_id),
            {
                "role": "user",
                "content": message,
            },
        ]

    def chat(self, session_id, message):

        message = message.strip()

        if not message:
            raise ValueError(
                "Message cannot be empty."
            )

        if len(message) > settings.max_message_length:
            raise ValueError(
                "Message is too long."
            )

        with self._lock:

            session = self.manager.ensure_active(
                session_id
            )

            history = self.manager.get_llm_history(
                session_id
            )

            initial_input_tokens = (
                session.token_usage.input_tokens
            )

            initial_output_tokens = (
                session.token_usage.output_tokens
            )

            # Safety classification must happen before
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

            behaviour_result = self.behaviour.analyse(
                message
            )

            proposed_state = self.behaviour.update_state(
                session.resident_state.model_copy(deep=True),
                behaviour_result,
            )

            input_tokens = safety_input_tokens
            output_tokens = safety_output_tokens

            if (
                behaviour_result.style
                == CommunicationStyle.FORCEFUL
            ):

                reply = (
                    "No, I am not comfortable with that. "
                    "Please respect my decision."
                )

            else:

                messages = self.build_messages(
                    session_id,
                    message,
                    proposed_state,
                    behaviour_result.style,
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

            # Persist the complete successful turn,
            # including state and token usage.

            updated_session = self.manager.record_turn(
                session_id=session_id,
                student_message=message,
                margaret_reply=reply,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                resident_state=proposed_state,
            )

            return ChatResponse(
                session_id=session_id,
                reply=reply,
                status=updated_session.status,
                speaker=MessageRole.MARGARET,
                safety_triggered=False,
            )

    def end_session(self, session_id):

        with self._lock:

            return self.manager.complete_session(
                session_id
            )

    def reset_session(self, session_id):

        with self._lock:

            self.manager.get_session(session_id)

            self.manager.delete_session(session_id)

            return self.start_session()


conversation_engine = ConversationEngine()
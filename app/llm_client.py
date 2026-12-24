"""Groq language model integration for CareSim AI."""

from dataclasses import dataclass

from groq import Groq

from app.config import settings


class LLMError(RuntimeError):
    """Raised when language model generation fails."""


@dataclass
class LLMResult:
    content: str
    input_tokens: int
    output_tokens: int


class LLMClient:

    def __init__(self):

        settings.validate()

        self.client = Groq(
            api_key=settings.groq_api_key,
            timeout=settings.request_timeout,
            max_retries=1,
        )

    def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResult:

        token_limit = (
            settings.max_response_tokens
            if max_tokens is None
            else max_tokens
        )

        total_input_tokens = 0
        total_output_tokens = 0

        try:

            for attempt in range(2):

                request = {
                    "model": settings.model_name,
                    "messages": messages,
                    "temperature": (
                        settings.temperature
                        if temperature is None
                        else temperature
                    ),
                    "max_completion_tokens": token_limit,
                }

                if "gpt-oss" in settings.model_name:
                    request["reasoning_effort"] = "low"

                response = self.client.chat.completions.create(
                    **request
                )

                usage = response.usage

                if usage:
                    total_input_tokens += usage.prompt_tokens or 0
                    total_output_tokens += usage.completion_tokens or 0

                if not response.choices:
                    raise LLMError(
                        "The model returned no choices."
                    )

                choice = response.choices[0]

                content = choice.message.content or ""

                if content.strip() and choice.finish_reason != "length":

                    return LLMResult(
                        content=content.strip(),
                        input_tokens=total_input_tokens,
                        output_tokens=total_output_tokens,
                    )

                if attempt == 0:
                    token_limit = max(token_limit * 2, 2048)

            raise LLMError(
                "The model returned an empty or incomplete "
                f"response after retry. "
                f"Finish reason: {choice.finish_reason}"
            )

        except LLMError:
            raise

        except Exception as exc:
            raise LLMError(
                "Language model request failed: "
                f"{type(exc).__name__}"
            ) from exc

    def verify_model(self) -> bool:

        try:

            models = self.client.models.list()

            return any(
                model.id == settings.model_name
                for model in models.data
            )

        except Exception as exc:

            raise LLMError(
                "Unable to verify model availability."
            ) from exc
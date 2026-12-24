"""Groq LLM integration for CareSim AI."""

from dataclasses import dataclass

from groq import Groq

from app.config import settings


class LLMError(RuntimeError):
    """Raised when the language model request fails."""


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

        try:
            response = self.client.chat.completions.create(
                model=settings.model_name,
                messages=messages,
                temperature=(
                    settings.temperature
                    if temperature is None
                    else temperature
                ),
                max_completion_tokens=(
                    settings.max_response_tokens
                    if max_tokens is None
                    else max_tokens
                ),
            )

            if not response.choices:
                raise LLMError("The model returned no choices.")

            content = response.choices[0].message.content

            if not content or not content.strip():
                raise LLMError("The model returned an empty response.")

            usage = response.usage

            return LLMResult(
                content=content.strip(),
                input_tokens=(
                    usage.prompt_tokens if usage else 0
                ),
                output_tokens=(
                    usage.completion_tokens if usage else 0
                ),
            )

        except LLMError:
            raise

        except Exception as exc:
            raise LLMError(
                f"Language model request failed: "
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

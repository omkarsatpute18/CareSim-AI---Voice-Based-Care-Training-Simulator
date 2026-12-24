"""Central configuration for CareSim AI."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "CareSim AI")

    groq_api_key: str = os.getenv("GROQ_API_KEY", "")

    model_name: str = os.getenv(
        "MODEL_NAME",
        "openai/gpt-oss-120b",
    )

    max_session_turns: int = int(
        os.getenv("MAX_SESSION_TURNS", "30")
    )

    session_ttl_seconds: int = int(
        os.getenv("SESSION_TTL_SECONDS", "1800")
    )

    max_message_length: int = 2000

    request_timeout: float = 30.0

    max_response_tokens: int = 2048

    temperature: float = 0.2
    session_storage: str = os.getenv(
        "SESSION_STORAGE", "memory"
    ).strip().lower()

    redis_rest_url: str = os.getenv(
        "UPSTASH_REDIS_REST_URL", ""
    )

    redis_rest_token: str = os.getenv(
        "UPSTASH_REDIS_REST_TOKEN", ""
    )

    def validate_storage(self) -> None:
        if self.session_storage not in {"memory", "redis"}:
            raise ValueError("Unsupported session storage.")

        if self.session_storage == "redis":
            if not self.redis_rest_url.strip():
                raise ValueError("Redis URL is missing.")

            if not self.redis_rest_token.strip():
                raise ValueError("Redis token is missing.")

    def validate(self) -> None:
        if not self.groq_api_key.strip():
            raise ValueError("GROQ_API_KEY is not configured.")

        if self.max_session_turns <= 0:
            raise ValueError("MAX_SESSION_TURNS must be positive.")

        if self.session_ttl_seconds <= 0:
            raise ValueError("SESSION_TTL_SECONDS must be positive.")


settings = Settings()
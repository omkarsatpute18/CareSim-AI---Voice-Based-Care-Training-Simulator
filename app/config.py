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

    # Session storage

    session_storage: str = os.getenv(
        "SESSION_STORAGE", "memory"
    ).strip().lower()

    redis_rest_url: str = os.getenv(
        "UPSTASH_REDIS_REST_URL", ""
    )

    redis_rest_token: str = os.getenv(
        "UPSTASH_REDIS_REST_TOKEN", ""
    )

    # Demonstration authentication

    demo_auth_required: bool = os.getenv(
        "DEMO_AUTH_REQUIRED", "false"
    ).strip().lower() == "true"

    demo_username: str = os.getenv(
        "DEMO_USERNAME", "reviewer"
    )

    demo_password: str = os.getenv(
        "DEMO_PASSWORD", ""
    )

    # Deployment environment

    hosted_environment: bool = (
        os.getenv("VERCEL", "") == "1"
    )

    # Request protection

    max_request_bytes: int = 16384

    demo_requests_per_minute: int = int(
        os.getenv("DEMO_REQUESTS_PER_MINUTE", "3")
    )

    demo_requests_per_day: int = int(
        os.getenv("DEMO_REQUESTS_PER_DAY", "30")
    )

    def validate_storage(self) -> None:

        if self.session_storage not in {"memory", "redis"}:
            raise ValueError("Unsupported session storage.")

        if self.session_storage == "redis":

            if not self.redis_rest_url.strip():
                raise ValueError("Redis URL is missing.")

            if not self.redis_rest_token.strip():
                raise ValueError("Redis token is missing.")

    def validate_security(self) -> None:

        if self.demo_auth_required:

            if not self.demo_username.strip():
                raise ValueError("Demo username is missing.")

            if len(self.demo_password) < 16:
                raise ValueError(
                    "Demo password must contain at least "
                    "16 characters."
                )

        if self.demo_requests_per_minute <= 0:
            raise ValueError(
                "Minute request limit must be positive."
            )

        if self.demo_requests_per_day <= 0:
            raise ValueError(
                "Daily request limit must be positive."
            )

        if self.hosted_environment:

            if not self.demo_auth_required:
                raise ValueError(
                    "Hosted demonstrations require authentication."
                )

            if self.session_storage != "redis":
                raise ValueError(
                    "Hosted demonstrations require Redis storage."
                )

    def validate(self) -> None:

        if not self.groq_api_key.strip():
            raise ValueError("GROQ_API_KEY is not configured.")

        if self.max_session_turns <= 0:
            raise ValueError(
                "MAX_SESSION_TURNS must be positive."
            )

        if self.session_ttl_seconds <= 0:
            raise ValueError(
                "SESSION_TTL_SECONDS must be positive."
            )

        self.validate_storage()
        self.validate_security()


settings = Settings()
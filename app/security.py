"""Authentication utilities for the hosted CareSim AI demo."""

import base64
import binascii
import secrets

from app.config import settings


def authenticate_demo(
    authorization: str | None,
) -> bool:
    """Validate HTTP Basic Authentication credentials."""

    if not settings.demo_auth_required:
        return True

    if not authorization:
        return False

    scheme, separator, encoded = authorization.partition(" ")

    if not separator or scheme.lower() != "basic":
        return False

    if not encoded or len(encoded) > 4096:
        return False

    try:

        decoded = base64.b64decode(
            encoded,
            validate=True,
        ).decode("utf-8")

        username, separator, password = decoded.partition(":")

        if not separator:
            return False

    except (ValueError, UnicodeError, binascii.Error):

        return False

    username_valid = secrets.compare_digest(
        username.encode("utf-8"),
        settings.demo_username.encode("utf-8"),
    )

    password_valid = secrets.compare_digest(
        password.encode("utf-8"),
        settings.demo_password.encode("utf-8"),
    )

    return username_valid and password_valid
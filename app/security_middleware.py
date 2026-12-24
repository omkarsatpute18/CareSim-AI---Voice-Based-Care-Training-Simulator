"""HTTP security middleware for CareSim AI."""

import re

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings

from app.security import authenticate_demo

from app.rate_limiter import (
    get_rate_limiter,
    RateLimitUnavailableError,
)


class SecurityMiddleware:
    """Protect hosted demonstration requests."""

    def __init__(self, app):

        self.app = app

        settings.validate_security()

    @staticmethod
    def is_ai_request(method, path):

        if method != "POST":
            return False

        if path == "/api/chat":
            return True

        return bool(
            re.fullmatch(
                r"/api/session/[^/]+/end",
                path,
            )
        )

    @staticmethod
    async def reject(
        scope,
        receive,
        send,
        status_code,
        detail,
        headers=None,
    ):

        response = JSONResponse(
            status_code=status_code,
            content={"detail": detail},
            headers=headers,
        )

        await response(scope, receive, send)

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":

            await self.app(scope, receive, send)

            return

        request = Request(scope)

        method = request.method

        path = request.url.path

        # Authentication

        if not authenticate_demo(
            request.headers.get("authorization")
        ):

            await self.reject(
                scope,
                receive,
                send,
                status_code=401,
                detail="Authentication required.",
                headers={
                    "WWW-Authenticate":
                        'Basic realm="CareSim AI"',
                    "Cache-Control": "no-store",
                },
            )

            return

        # Request size protection

        content_length = request.headers.get(
            "content-length"
        )

        if content_length is not None:

            try:

                declared_length = int(content_length)

                if declared_length < 0:
                    raise ValueError

            except ValueError:

                await self.reject(
                    scope,
                    receive,
                    send,
                    status_code=400,
                    detail="Invalid Content-Length.",
                )

                return

            if declared_length > settings.max_request_bytes:

                await self.reject(
                    scope,
                    receive,
                    send,
                    status_code=413,
                    detail="Request body is too large.",
                )

                return

        # Enforce actual body size, including requests
        # without a Content-Length header.

        if method in {"POST", "PUT", "PATCH", "DELETE"}:

            body = bytearray()

            while True:

                message = await receive()

                if message["type"] == "http.disconnect":
                    return

                if message["type"] != "http.request":
                    continue

                body.extend(message.get("body", b""))

                if len(body) > settings.max_request_bytes:

                    await self.reject(
                        scope,
                        receive,
                        send,
                        status_code=413,
                        detail="Request body is too large.",
                    )

                    return

                if not message.get("more_body", False):
                    break

            delivered = False

            async def replay_receive():

                nonlocal delivered

                if not delivered:

                    delivered = True

                    return {
                        "type": "http.request",
                        "body": bytes(body),
                        "more_body": False,
                    }

                return await receive()

            downstream_receive = replay_receive

        else:

            downstream_receive = receive

        # Shared rate limits for hosted AI requests.
        # Stop and reset endpoints remain exempt.

        normalized_path = path.rstrip("/") or "/"

        if (
            settings.demo_auth_required
            and self.is_ai_request(method, normalized_path)
        ):

            try:

                limiter = await run_in_threadpool(
                    get_rate_limiter
                )

                result = await run_in_threadpool(
                    limiter.check
                )

            except RateLimitUnavailableError:

                await self.reject(
                    scope,
                    downstream_receive,
                    send,
                    status_code=503,
                    detail=(
                        "The demonstration service is "
                        "temporarily unavailable."
                    ),
                )

                return

            if not result.allowed:

                await self.reject(
                    scope,
                    downstream_receive,
                    send,
                    status_code=429,
                    detail=(
                        "Demonstration request limit reached. "
                        "Please wait before trying again. "
                        "You can still stop the simulation."
                    ),
                    headers={
                        "Retry-After": str(result.retry_after)
                    },
                )

                return

        # Security response headers

        async def secure_send(message):

            if message["type"] == "http.response.start":

                headers = list(
                    message.get("headers", [])
                )

                existing = {
                    key.lower()
                    for key, value in headers
                }

                security_headers = [
                    (
                        b"x-content-type-options",
                        b"nosniff",
                    ),
                    (
                        b"x-frame-options",
                        b"DENY",
                    ),
                    (
                        b"referrer-policy",
                        b"no-referrer",
                    ),
                    (
                        b"permissions-policy",
                        b"microphone=(self), camera=()",
                    ),
                    (
                        b"cache-control",
                        b"no-store",
                    ),
                ]

                for key, value in security_headers:

                    if key not in existing:

                        headers.append((key, value))

                message["headers"] = headers

            await send(message)

        await self.app(
            scope,
            downstream_receive,
            secure_send,
        )
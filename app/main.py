"""FastAPI application for CareSim AI."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.conversation_engine import conversation_engine
from app.feedback_engine import feedback_engine, FeedbackError
from app.llm_client import LLMError
from app.persona import TRAINER_REFERRAL_MESSAGE

from app.schemas import (
    ChatRequest,
    ChatResponse,
    SessionStatus,
)

from app.session_manager import (
    session_manager,
    SessionNotFoundError,
    SessionStateError,
    SessionConflictError,
)
from app.security_middleware import SecurityMiddleware


BASE_DIR = Path(__file__).resolve().parent.parent


app = FastAPI(
    title=settings.app_name,
    description="Voice-based educational care-training simulator.",
    version="1.0.0",
)
settings.validate_security()

app.add_middleware(SecurityMiddleware)

app.mount(
    "/static",
    StaticFiles(
        directory=str(BASE_DIR / "static")
    ),
    name="static",
)


templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


# ==========================================================
# CENTRALIZED EXCEPTION HANDLING
# ==========================================================


@app.exception_handler(SessionNotFoundError)
async def session_not_found_handler(
    request: Request,
    exc: SessionNotFoundError,
):

    return JSONResponse(
        status_code=404,
        content={
            "detail": "Session not found or expired."
        },
    )


@app.exception_handler(SessionStateError)
async def session_state_handler(
    request: Request,
    exc: SessionStateError,
):

    return JSONResponse(
        status_code=409,
        content={
            "detail": str(exc)
        },
    )


@app.exception_handler(SessionConflictError)
async def session_conflict_handler(
    request: Request,
    exc: SessionConflictError,
):

    return JSONResponse(
        status_code=409,
        content={
            "detail": str(exc)
        },
    )


@app.exception_handler(LLMError)
async def llm_error_handler(
    request: Request,
    exc: LLMError,
):

    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "The conversation service is temporarily "
                "unavailable. Please try again."
            )
        },
    )


@app.exception_handler(FeedbackError)
async def feedback_error_handler(
    request: Request,
    exc: FeedbackError,
):

    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "The session has ended, but feedback "
                "is temporarily unavailable. "
                "You may retry feedback generation."
            )
        },
    )


# ==========================================================
# RESPONSE HELPERS
# ==========================================================


def get_session_or_404(session_id: str):

    return session_manager.get_session(session_id)


def session_payload(session):

    return {
        "session_id": session.session_id,
        "status": session.status.value,
        "revision": session.revision,
        "turn_count": session.turn_count,
        "max_turns": settings.max_session_turns,
        "token_usage": {
            "input_tokens": (
                session.token_usage.input_tokens
            ),
            "output_tokens": (
                session.token_usage.output_tokens
            ),
            "total_tokens": (
                session.token_usage.total_tokens
            ),
        },
    }


def feedback_payload(session):

    return {
        **session_payload(session),
        "feedback": (
            session.feedback.model_dump(mode="json")
            if session.feedback is not None
            else None
        ),
    }


# ==========================================================
# FRONTEND AND HEALTH
# ==========================================================


@app.get("/", response_class=HTMLResponse)
def index(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
        },
    )


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "application": settings.app_name,
        "version": "1.0.0",
    }


# ==========================================================
# SESSION CREATION
# ==========================================================


@app.post("/api/session/start", status_code=201)
def start_session():

    session = conversation_engine.start_session()

    return {
        **session_payload(session),
        "greeting": session.history[0].content,
        "speaker": "margaret",
    }


# ==========================================================
# CONVERSATION
# ==========================================================


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:

        return conversation_engine.chat(
            session_id=request.session_id,
            message=request.message,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


# ==========================================================
# SESSION RETRIEVAL
# ==========================================================


@app.get("/api/session/{session_id}")
def get_session(session_id: str):

    session = get_session_or_404(session_id)

    return session_payload(session)


# ==========================================================
# SESSION COMPLETION AND FEEDBACK
# ==========================================================


@app.post("/api/session/{session_id}/end")
def end_session(session_id: str):

    session = get_session_or_404(session_id)

    # Never generate assessment feedback for a
    # safety-paused session.

    if session.status == SessionStatus.PAUSED:

        raise HTTPException(
            status_code=409,
            detail=(
                "This session was paused. "
                "Please speak with your trainer."
            ),
        )

    # Complete active sessions atomically.

    if session.status == SessionStatus.ACTIVE:

        session = conversation_engine.end_session(
            session_id
        )

    # Do not generate feedback for empty conversations.

    if session.turn_count == 0:

        return {
            **session_payload(session),
            "feedback": None,
            "message": (
                "Session ended. There was insufficient "
                "conversation to generate feedback."
            ),
        }

    # Return cached feedback if it already exists.

    if session.feedback is not None:

        return feedback_payload(session)

    # Generate feedback using the completed session snapshot.

    session.feedback = feedback_engine.generate(
        session
    )

    try:

        # Persist feedback using the expected revision.
        # Capture the updated session returned by the manager.

        session = session_manager.save_session(
            session
        )

    except SessionConflictError:

        # Another request may have generated and
        # persisted feedback first.

        latest = get_session_or_404(session_id)

        if (
            latest.status == SessionStatus.COMPLETED
            and latest.feedback is not None
        ):

            return feedback_payload(latest)

        # No valid cached feedback is available.

        raise

    return feedback_payload(session)


# ==========================================================
# SAFETY STOP
# ==========================================================


@app.post("/api/session/{session_id}/stop")
def stop_session(session_id: str):

    session = get_session_or_404(session_id)

    if session.status == SessionStatus.COMPLETED:

        raise HTTPException(
            status_code=409,
            detail="The session has already ended.",
        )

    # No global API lock is held during LLM generation.
    # This operation can therefore be processed independently.

    session = session_manager.pause_session(
        session_id
    )

    return {
        **session_payload(session),
        "message": TRAINER_REFERRAL_MESSAGE,
        "speaker": "system",
        "safety_triggered": True,
    }


# ==========================================================
# SESSION RESET
# ==========================================================


@app.post("/api/session/{session_id}/reset")
def reset_session(session_id: str):

    get_session_or_404(session_id)

    session = conversation_engine.reset_session(
        session_id
    )

    return {
        **session_payload(session),
        "greeting": session.history[0].content,
        "speaker": "margaret",
    }


# ==========================================================
# SESSION DELETION
# ==========================================================


@app.delete("/api/session/{session_id}")
def delete_session(session_id: str):

    deleted = session_manager.delete_session(
        session_id
    )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Session not found.",
        )

    return {
        "deleted": True,
        "message": "Session data removed from storage.",
    }
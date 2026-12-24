"""FastAPI application for CareSim AI."""

from pathlib import Path
from threading import RLock

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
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
)


BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(
    title=settings.app_name,
    description="Voice-based educational care-training simulator.",
    version="1.0.0",
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

# Serialize session operations for this single-process prototype.
api_lock = RLock()


def get_session_or_404(session_id: str):

    try:

        return session_manager.get_session(session_id)

    except SessionNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Session not found or expired.",
        ) from exc


def session_payload(session):

    return {
        "session_id": session.session_id,
        "status": session.status.value,
        "turn_count": session.turn_count,
        "max_turns": settings.max_session_turns,
        "token_usage": {
            "input_tokens": session.token_usage.input_tokens,
            "output_tokens": session.token_usage.output_tokens,
            "total_tokens": session.token_usage.total_tokens,
        },
    }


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


@app.post("/api/session/start", status_code=201)
def start_session():

    with api_lock:

        session = conversation_engine.start_session()

        return {
            **session_payload(session),
            "greeting": session.history[0].content,
            "speaker": "margaret",
        }


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    with api_lock:

        try:

            return conversation_engine.chat(
                session_id=request.session_id,
                message=request.message,
            )

        except SessionNotFoundError as exc:

            raise HTTPException(
                status_code=404,
                detail="Session not found or expired.",
            ) from exc

        except SessionStateError as exc:

            raise HTTPException(
                status_code=409,
                detail=str(exc),
            ) from exc

        except ValueError as exc:

            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc

        except LLMError as exc:

            raise HTTPException(
                status_code=503,
                detail=(
                    "The conversation service is temporarily "
                    "unavailable. Please try again."
                ),
            ) from exc


@app.get("/api/session/{session_id}")
def get_session(session_id: str):

    with api_lock:

        session = get_session_or_404(session_id)

        return session_payload(session)


@app.post("/api/session/{session_id}/end")
def end_session(session_id: str):

    with api_lock:

        session = get_session_or_404(session_id)

        # Never convert a safety-paused session into
        # a completed assessment session.
        if session.status == SessionStatus.PAUSED:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This session was paused. "
                    "Please speak with your trainer."
                ),
            )

        if session.status == SessionStatus.ACTIVE:

            session = conversation_engine.end_session(
                session_id
            )

        if session.turn_count == 0:

            return {
                **session_payload(session),
                "feedback": None,
                "message": (
                    "Session ended. There was insufficient "
                    "conversation to generate feedback."
                ),
            }

        # Reuse previously generated feedback.
        if session.feedback is not None:

            return {
                **session_payload(session),
                "feedback": session.feedback.model_dump(
                    mode="json"
                ),
            }

        try:

            session.feedback = feedback_engine.generate(
                session
            )
            session_manager.save_session(session)

        except FeedbackError as exc:

            raise HTTPException(
                status_code=503,
                detail=(
                    "The session has ended, but feedback "
                    "is temporarily unavailable. "
                    "You may retry feedback generation."
                ),
            ) from exc

        return {
            **session_payload(session),
            "feedback": session.feedback.model_dump(
                mode="json"
            ),
        }


@app.post("/api/session/{session_id}/stop")
def stop_session(session_id: str):

    with api_lock:

        session = get_session_or_404(session_id)

        if session.status == SessionStatus.COMPLETED:

            raise HTTPException(
                status_code=409,
                detail="The session has already ended.",
            )

        session = session_manager.pause_session(session_id)

        return {
            **session_payload(session),
            "message": TRAINER_REFERRAL_MESSAGE,
            "speaker": "system",
            "safety_triggered": True,
        }


@app.post("/api/session/{session_id}/reset")
def reset_session(session_id: str):

    with api_lock:

        get_session_or_404(session_id)

        session = conversation_engine.reset_session(
            session_id
        )

        return {
            **session_payload(session),
            "greeting": session.history[0].content,
            "speaker": "margaret",
        }


@app.delete("/api/session/{session_id}")
def delete_session(session_id: str):

    with api_lock:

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
            "message": "Session data removed from memory.",
        }
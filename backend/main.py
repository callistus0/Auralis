# backend/main.py
from __future__ import annotations

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import text
import json, os
from dotenv import load_dotenv

# ---------------------------------------------------------------------
# 🔧 Environment Setup
# ---------------------------------------------------------------------
load_dotenv()
if not os.getenv("OPENAI_API_KEY"):
    print("⚠️ WARNING: OPENAI_API_KEY not found — check your .env file")
else:
    print("✅ OPENAI_API_KEY loaded successfully!")

# ---------------------------------------------------------------------
# 📦 Local Imports
# ---------------------------------------------------------------------
from backend.database import get_db
from backend.models import Session as DbSession, Message as DbMessage, LogEvent as DbLogEvent
from backend.safety import check_safety
from backend.intent_engine import detect_intent
from backend.emotion_engine import detect_emotion
from backend.empathy_engine import generate_empathy
from backend.empathy_bank import choose, EMP_GREETING, EMP_SILENCE, EMP_ACK, EMP_STRESSED
from backend.checkin_routes import router as checkin_router

# ---------------------------------------------------------------------
# 🚀 FastAPI Initialization
# ---------------------------------------------------------------------
app = FastAPI(
    title="Auralis Health API v6",
    version="6.0",
    description="Hippocratic-inspired AI backend with model-driven empathy, memory, and daily check-ins."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------
# 🧩 Schemas
# ---------------------------------------------------------------------
class ConverseIn(BaseModel):
    session_id: Optional[int] = None
    user_text: Optional[str] = ""
    lang: str = "en"
    user_name: Optional[str] = None
    want_repeat: bool = False


class ConverseOut(BaseModel):
    session_id: int
    reply_text: str
    intent: str
    emotion: str
    safety: Dict[str, Any]
    source: str = "model"
    logged: bool = True


# ---------------------------------------------------------------------
# 🧠 Utility Helpers
# ---------------------------------------------------------------------
def _ensure_session(db, session_id: Optional[int], user_name: Optional[str]) -> DbSession:
    """Ensure a conversation session exists or create a new one."""
    if session_id:
        s = db.query(DbSession).filter(DbSession.id == session_id).first()
        if s:
            return s
    new_s = DbSession(user_name=user_name or "User")
    db.add(new_s)
    db.commit()
    db.refresh(new_s)
    return new_s


def _log_message(db, session_id: int, sender: str, text: str,
                 intent=None, emotion=None, safety=None, source="model"):
    """Safely store user and assistant messages."""
    try:
        msg = DbMessage(
            session_id=session_id,
            sender=sender,
            text=text or "",
            intent=intent,
            emotion=emotion,
            safety=json.dumps(safety or {}, ensure_ascii=False),
            source=source,
            timestamp=datetime.utcnow(),
        )
        db.add(msg)
        db.commit()
    except Exception as e:
        db.rollback()
        _log_event(db, session_id, "log_error", f"Failed to save message ({sender}): {e}")


def _log_event(db, session_id: int, event_type: str, message: str):
    """Store backend events (for debugging or auditing)."""
    try:
        db.add(DbLogEvent(
            session_id=session_id,
            event_type=event_type,
            message=message[:4000],
            created_at=datetime.utcnow()
        ))
        db.commit()
    except Exception:
        db.rollback()


# ---------------------------------------------------------------------
# 🩺 Health Check
# ---------------------------------------------------------------------
@app.get("/")
def home():
    return {"message": "✅ Auralis Health API v6 running successfully."}


@app.get("/db/test")
def db_test(db=Depends(get_db)):
    """Quick database connectivity test."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "message": "✅ Database connection successful!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")


# ---------------------------------------------------------------------
# 💬 Conversational Logic
# ---------------------------------------------------------------------
@app.post("/converse", response_model=ConverseOut)
def converse(payload: ConverseIn, db=Depends(get_db)) -> ConverseOut:
    """
    Core endpoint for empathetic conversation.
    Handles user messages, detects intent/emotion,
    and generates appropriate model-based or fallback empathy.
    """
    session = _ensure_session(db, payload.session_id, payload.user_name)
    session_id = session.id
    user_text = (payload.user_text or "").strip()

    # 1️⃣ Safety Check
    safety = check_safety(user_text) if user_text else {"crisis": False}
    _log_event(db, session_id, "safety_scan", json.dumps(safety))

    # 2️⃣ Handle Silence or Start
    if not user_text:
        reply = choose(EMP_GREETING, payload.lang)
        _log_message(db, session_id, "assistant", reply, "greeting", "calm", safety)
        return ConverseOut(
            session_id=session_id,
            reply_text=reply,
            intent="greeting",
            emotion="calm",
            safety=safety
        )

    # 3️⃣ Intent + Emotion
    intent = detect_intent(user_text)
    emotion = detect_emotion(user_text)
    _log_message(db, session_id, "user", user_text, intent, emotion, safety, source="user")

    # 4️⃣ Crisis Override
    if safety.get("crisis"):
        reply = (
            "I'm really sorry you're feeling this way. "
            "You deserve support. If you’re in danger, please contact your local emergency services "
            "or reach out to a trusted person."
        )
        _log_message(db, session_id, "assistant", reply, "crisis_support", "concerned", safety)
        _log_event(db, session_id, "escalation", "crisis_detected")
        return ConverseOut(
            session_id=session_id,
            reply_text=reply,
            intent="crisis_support",
            emotion="concerned",
            safety=safety
        )

    # 5️⃣ Empathy Generation (LLM)
    reply = generate_empathy(intent, emotion, payload.lang, session_id=session_id, user_text=user_text)

    # Fallback to empathy bank
    if not reply or reply.startswith("⚠️") or "error" in reply.lower():
        if emotion == "stressed":
            reply = choose(EMP_STRESSED, payload.lang)
        elif emotion == "calm":
            reply = choose(EMP_ACK, payload.lang)
        else:
            reply = choose(EMP_GREETING, payload.lang)

    _log_message(db, session_id, "assistant", reply, intent, emotion, safety, source="model")

    return ConverseOut(
        session_id=session_id,
        reply_text=reply,
        intent=intent,
        emotion=emotion,
        safety=safety,
        source="model"
    )


# ---------------------------------------------------------------------
# 🌤️ Daily Check-In Endpoint (from checkin_routes)
# ---------------------------------------------------------------------
app.include_router(checkin_router)

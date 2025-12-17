# backend/main.py
from __future__ import annotations

import os
import json
from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import text
from dotenv import load_dotenv

from backend.database import get_db, init_db
from backend.models import Session as DbSession, Message as DbMessage, LogEvent as DbLogEvent
from backend.safety import check_safety
from backend.intent_engine import detect_intent
from backend.emotion_engine import detect_emotion
from backend.empathy_engine import generate_empathy
from backend.empathy_bank import choose, EMP_ACK, EMP_STRESSED
from backend.checkin_routes import router as checkin_router
from backend.forms_routes import router as forms_router

load_dotenv()
if not os.getenv("OPENAI_API_KEY"):
    print("⚠️ WARNING: OPENAI_API_KEY not found — check your .env file")
else:
    print("✅ OPENAI_API_KEY loaded successfully!")

app = FastAPI(
    title="Auralis Health API",
    version="6.6",
    description="Hippocratic, neuro-affirming AI health companion backend.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()
    print("✅ Database tables ensured (create_all).")

# -----------------------------
# Schemas
# -----------------------------
class ConverseIn(BaseModel):
    session_id: Optional[int] = None
    user_text: Optional[str] = ""
    lang: str = "en"
    user_name: Optional[str] = None

class ConverseOut(BaseModel):
    session_id: int
    reply_text: str
    intent: str
    emotion: str
    safety: Dict[str, Any]
    source: str = "model"
    logged: bool = True

# -----------------------------
# Helpers
# -----------------------------
def ensure_session(db, session_id: Optional[int], user_name: Optional[str]) -> DbSession:
    if session_id is not None:
        existing = db.query(DbSession).filter(DbSession.id == session_id).first()
        if existing:
            return existing

    new_session = DbSession(user_name=user_name or "User")
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session

def log_event(db, session_id: int, event_type: str, message: str):
    try:
        db.add(DbLogEvent(
            session_id=session_id,
            event_type=event_type,
            message=(message or "")[:4000],
            created_at=datetime.utcnow(),
        ))
        db.commit()
    except Exception:
        db.rollback()

def log_message(
    db,
    session_id: int,
    sender: str,
    text: str,
    intent: Optional[str] = None,
    emotion: Optional[str] = None,
    safety: Optional[Dict[str, Any]] = None,
    source: str = "model",
):
    try:
        db.add(DbMessage(
            session_id=session_id,
            sender=sender,
            text=text or "",
            intent=intent,
            emotion=emotion,
            safety=json.dumps(safety or {}, ensure_ascii=False),
            source=source,
            timestamp=datetime.utcnow(),
        ))
        db.commit()
    except Exception as e:
        db.rollback()
        log_event(db, session_id, "log_error", str(e))

# -----------------------------
# Health
# -----------------------------
@app.get("/")
def home():
    return {"message": "✅ Auralis Health API running successfully."}

@app.get("/db/test")
def db_test(db=Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------
# Conversation
# -----------------------------
@app.post("/converse", response_model=ConverseOut)
def converse(payload: ConverseIn, db=Depends(get_db)) -> ConverseOut:
    user_text = (payload.user_text or "").strip()

    # ✅ Only create/ensure session once per call
    session = ensure_session(db, payload.session_id, payload.user_name)
    session_id = session.id

    # ✅ Prevent “phantom replies” on Streamlit reruns
    if user_text == "":
        return ConverseOut(
            session_id=session_id,
            reply_text="",
            intent="silence",
            emotion="neutral",
            safety={"crisis": False},
            source="none",
            logged=False,
        )

    safety = check_safety(user_text)
    log_event(db, session_id, "safety_scan", json.dumps(safety))

    intent = detect_intent(user_text)
    emotion = detect_emotion(user_text)

    log_message(db, session_id, "user", user_text, intent, emotion, safety, source="user")

    if safety.get("crisis"):
        reply = (
            "I’m really sorry you’re feeling this way. "
            "You’re not alone. Please reach out to someone you trust. "
            "If you’re in immediate danger, contact local emergency services."
        )
        log_message(db, session_id, "assistant", reply, "crisis", "concerned", safety, source="safety")
        return ConverseOut(
            session_id=session_id,
            reply_text=reply,
            intent="crisis",
            emotion="concerned",
            safety=safety,
            source="safety",
            logged=True,
        )

    reply = generate_empathy(
        intent=intent,
        emotion=emotion,
        lang=payload.lang,
        session_id=session_id,
        user_text=user_text,
    )

    source = "model"
    if (not reply) or reply.startswith("⚠️"):
        log_event(db, session_id, "engine_error", reply or "empty_reply")
        reply = choose(EMP_STRESSED, payload.lang) if emotion == "stressed" else choose(EMP_ACK, payload.lang)
        source = "bank"

    log_message(db, session_id, "assistant", reply, intent, emotion, safety, source=source)

    return ConverseOut(
        session_id=session_id,
        reply_text=reply,
        intent=intent,
        emotion=emotion,
        safety=safety,
        source=source,
        logged=True,
    )

# ✅ Routers
app.include_router(checkin_router)
app.include_router(forms_router)

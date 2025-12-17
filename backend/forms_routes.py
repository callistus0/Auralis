# backend/forms_routes.py
import json
from typing import Dict, Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session as OrmSession

from backend.database import get_db
from backend.models import FormResponse, Session as DbSession

router = APIRouter(prefix="/forms", tags=["forms"])


# -----------------------------
# Simple AQ demo questionnaire
# -----------------------------
AQ_10_DEMO = [
    {"id": 1, "text": "I often notice small sounds when others do not."},
    {"id": 2, "text": "I usually concentrate more on the whole picture, rather than the small details."},
    {"id": 3, "text": "I find it easy to do more than one thing at once."},
    {"id": 4, "text": "If there is an interruption, I can switch back very quickly."},
    {"id": 5, "text": "I find it easy to 'read between the lines' when someone is talking to me."},
    {"id": 6, "text": "I know how to tell if someone listening to me is getting bored."},
    {"id": 7, "text": "When I’m reading a story, I find it difficult to work out the characters’ intentions."},
    {"id": 8, "text": "I like to collect information about categories of things."},
    {"id": 9, "text": "I find it easy to work out what someone is thinking or feeling just by looking at their face."},
    {"id": 10, "text": "I find it hard to make new friends."},
]

AQ_OPTIONS = [
    "Definitely agree",
    "Slightly agree",
    "Slightly disagree",
    "Definitely disagree",
]


class SubmitFormIn(BaseModel):
    session_id: int
    form_name: str = "AQ"
    answers: Dict[str, Any]  # e.g. {"1": "Definitely agree", ...}


@router.get("/aq")
def get_aq_form():
    return {"form_name": "AQ", "questions": AQ_10_DEMO, "options": AQ_OPTIONS}


@router.post("/submit")
def submit_form(payload: SubmitFormIn, db: OrmSession = Depends(get_db)):
    # ensure session exists
    s = db.query(DbSession).filter(DbSession.id == payload.session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")

    fr = FormResponse(
        session_id=payload.session_id,
        form_name=payload.form_name,
        answers_json=json.dumps(payload.answers, ensure_ascii=False),
    )
    db.add(fr)
    db.commit()
    db.refresh(fr)

    return {"ok": True, "form_response_id": fr.id}

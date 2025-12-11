# backend/checkin_routes.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from backend.database import get_db
from backend.models import CheckIn
from backend.memory_manager import record_emotion

router = APIRouter(prefix="/checkin", tags=["Check-in"])

@router.post("/")
def record_checkin(data: dict, db: Session = Depends(get_db)):
    """
    Record a user's daily check-in.
    Expected: { mood, energy, sensory, notes }
    """
    try:
        mood = data.get("mood")
        energy = data.get("energy")
        sensory = data.get("sensory")
        notes = data.get("notes", "")

        checkin = CheckIn(
            mood=mood,
            energy=energy,
            sensory=sensory,
            notes=notes,
            created_at=datetime.utcnow()
        )
        db.add(checkin)
        db.commit()

        # Update emotional memory
        if mood <= 3 or energy <= 3 or sensory >= 7:
            record_emotion("daily_checkin", "stressed")
        elif mood >= 7 and energy >= 7:
            record_emotion("daily_checkin", "calm")
        else:
            record_emotion("daily_checkin", "neutral")

        return {"status": "ok", "message": "✅ Check-in saved successfully."}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))




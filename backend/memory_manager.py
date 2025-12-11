# backend/memory_manager.py
import json, os
from typing import Dict, Any, List
from datetime import datetime

MEMORY_FILE = os.path.join(os.path.dirname(__file__), "data", "memory.json")

# Ensure data directory exists
os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)


def _load_memory() -> Dict[str, Any]:
    """Load entire memory file."""
    if not os.path.exists(MEMORY_FILE):
        return {}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_memory(memory: Dict[str, Any]):
    """Write memory back to disk."""
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Could not save memory: {e}")


def load_session(session_id: int) -> Dict[str, Any]:
    """Load stored memory for a specific session."""
    memory = _load_memory()
    return memory.get(
        str(session_id),
        {
            "stage": "greeting",
            "mode": None,
            "history": [],
            "emotions": [],
            "last_reflection": None,
        },
    )


def save_session(session_id: int, context: Dict[str, Any]):
    """Save or update a session context."""
    memory = _load_memory()
    memory[str(session_id)] = context
    _save_memory(memory)


def record_emotion(session_id: int, emotion: str):
    """Append detected emotion to memory for trend analysis."""
    ctx = load_session(session_id)
    ctx.setdefault("emotions", [])
    ctx["emotions"].append({"emotion": emotion, "timestamp": datetime.utcnow().isoformat()})

    # Keep memory manageable (only last 20 emotions)
    ctx["emotions"] = ctx["emotions"][-20:]
    save_session(session_id, ctx)


def analyze_emotion_trend(session_id: int) -> str:
    """Return a reflection summary based on stored emotions."""
    ctx = load_session(session_id)
    emos = [e["emotion"] for e in ctx.get("emotions", []) if e.get("emotion")]
    if not emos:
        return "I don’t have enough recent emotion data yet to spot a pattern."

    recent = emos[-5:]  # last few emotions
    dominant = max(set(recent), key=recent.count)

    # Simple reflection
    if dominant in ["stressed", "sad"]:
        return "I noticed some stress or sadness recently. Would you like to slow down or talk about it?"
    elif dominant in ["calm"]:
        return "You’ve seemed calm in recent talks — that’s encouraging progress."
    elif dominant in ["unsure"]:
        return "You’ve sounded uncertain lately. Would you like some guidance or reassurance?"
    else:
        return "Your emotional tone has varied — that’s completely normal."


def clear_all():
    """Reset all memory."""
    _save_memory({})

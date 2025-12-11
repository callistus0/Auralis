# backend/intent_engine.py
def detect_intent(text: str) -> str:
    if not text or text.strip() == "":
        return "silence"
    t = text.lower()
    if any(k in t for k in ["repeat", "again", "say that"]):
        return "repeat"
    if any(k in t for k in ["stop", "pause", "break", "later"]):
        return "pause"
    if any(k in t for k in ["i feel", "feeling", "sad", "anxious", "overwhelmed"]):
        return "feeling"
    if any(k in t for k in ["help", "advice", "support"]):
        return "ask_help"
    return "describe"

# backend/emotion_engine.py
def detect_emotion(text: str) -> str:
    t = (text or "").lower()
    if any(k in t for k in ["overwhelmed", "stressed", "too much", "panic", "anxious"]):
        return "stressed"
    if any(k in t for k in ["sad", "down", "depressed", "lonely", "not fine"]):
        return "sad"
    if any(k in t for k in ["confused", "unsure", "not sure", "don't know"]):
        return "unsure"
    if any(k in t for k in ["headache", "pain", "hurt", "sick"]):
        return "physical_discomfort"
    return "calm"


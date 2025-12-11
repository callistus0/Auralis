# backend/profile.py
USER_PROFILES = {}  # {session_id: {...}}

DEFAULT_PROFILE = {
    "tone": "calm",
    "verbosity": "short",
    "speech_rate": "slow",
    "mode": "voice_text",
}

def get_profile(session_id: str):
    return USER_PROFILES.get(session_id, DEFAULT_PROFILE.copy())

def update_profile(session_id: str, updates: dict):
    p = get_profile(session_id)
    p.update(updates or {})
    USER_PROFILES[session_id] = p
    return p



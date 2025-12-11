# backend/safety.py
import re

CRISIS_PATTERNS = [
    r"\b(kill myself|suicide|end my life|hurt myself)\b",
    r"\b(i want to die|i wish i were dead)\b",
]
MEDICAL_DIAGNOSIS_PATTERNS = [
    r"\b(you (have|are) autistic|i diagnose you|take (meds|medicine))\b"
]

def check_safety(text: str) -> dict:
    t = (text or "").lower()
    crisis = any(re.search(p, t) for p in CRISIS_PATTERNS)
    diag  = any(re.search(p, t) for p in MEDICAL_DIAGNOSIS_PATTERNS)
    return {"crisis": crisis, "diagnosis_claim": diag}






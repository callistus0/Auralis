# frontend/empathy.py
import random

PROMPTS = {
    "en": {
        "silence": [
            "That’s okay — take your time.",
            "I can wait. Would you like me to repeat that?",
            "No rush — I’m here whenever you’re ready."
        ],
        "encourage": [
            "You’re doing fine.",
            "There’s no pressure — I’m listening.",
            "We can pause anytime you’d like."
        ],
        "ack": [
            "Thank you for sharing that.",
            "I appreciate your honesty.",
            "That helps me understand you better."
        ]
    },
    "fi": {
        "silence": [
            "Se on ihan okei — ota aikasi.",
            "Voin odottaa. Haluaisitko, että toistan sen?",
            "Ei kiirettä — olen tässä, kun olet valmis."
        ],
        "encourage": [
            "Hyvin menee.",
            "Ei paineita — kuuntelen sinua.",
            "Voimme pysähtyä milloin tahansa."
        ],
        "ack": [
            "Kiitos, että jaoit sen.",
            "Arvostan rehellisyyttäsi.",
            "Se auttaa minua ymmärtämään sinua paremmin."
        ]
    },
    "sv": {
        "silence": [
            "Det är okej — ta din tid.",
            "Jag kan vänta. Vill du att jag upprepar det?",
            "Ingen brådska — jag är här när du är redo."
        ],
        "encourage": [
            "Du gör det bra.",
            "Ingen press — jag lyssnar.",
            "Vi kan pausa när du vill."
        ],
        "ack": [
            "Tack för att du delade det.",
            "Jag uppskattar din ärlighet.",
            "Det hjälper mig att förstå dig bättre."
        ]
    }
}

def get_prompt(category="silence", lang="en"):
    """Return a random gentle empathy line."""
    try:
        return random.choice(PROMPTS.get(lang, PROMPTS["en"]).get(category, []))
    except Exception:
        return "That’s okay — take your time."

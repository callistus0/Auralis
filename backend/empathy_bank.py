# backend/empathy_bank.py
import random

EMP_GREETING = {
    "en": [
        "Hi, I’m Auralis. How are you feeling today?",
        "Hello, I’m Auralis — your calm support companion. How’s your day going?"
    ],
    "fi": [
        "Hei, olen Auralis. Miltä sinusta tuntuu tänään?",
        "Hei, olen Auralis — rauhallinen tukikumppanisi. Miten päiväsi sujuu?"
    ],
    "sv": [
        "Hej, jag heter Auralis. Hur känner du dig idag?",
        "Hej, jag är Auralis — din lugna stödperson. Hur mår du idag?"
    ],
}

EMP_SILENCE = {
    "en": ["That’s okay — take your time.", "No rush — I’ll be here when you’re ready."],
    "fi": ["Se on ihan okei — ota aikasi.", "Ei kiirettä — olen täällä, kun olet valmis."],
    "sv": ["Det är okej — ta din tid.", "Ingen brådska — jag är här när du är redo."],
}

EMP_ACK = {
    "en": ["Thank you for sharing that.", "I appreciate you trusting me with that."],
    "fi": ["Kiitos, että jaoit sen.", "Arvostan, että luotat minuun."],
    "sv": ["Tack för att du delade det.", "Jag uppskattar att du litar på mig."],
}

EMP_STRESSED = {
    "en": [
        "That sounds heavy. Would you like to slow down for a bit?",
        "It seems like a lot — would taking a short pause help?"
    ],
    "fi": [
        "Kuulostaa raskaalta. Haluaisitko edetä rauhallisemmin?",
        "Vaikuttaa paljolta — auttaisiko pieni tauko?"
    ],
    "sv": [
        "Det låter tungt. Vill du ta det lugnare en stund?",
        "Det verkar mycket — vill du ta en liten paus?"
    ],
}

def choose(lines, lang):
    """Return a random empathy line in the chosen language (default English)."""
    try:
        return random.choice(lines.get(lang, lines["en"]))
    except Exception:
        return random.choice(lines["en"])

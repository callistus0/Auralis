# backend/empathy_engine.py
import os, time
from openai import OpenAI
from backend.safety import check_safety
from backend.memory_manager import load_session, save_session

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """
You are Auralis, a Hippocratic, neuro-affirming health companion.
Goals:
- Be literal, kind, and clear.
- Do not diagnose or prescribe.
- Use short sentences (max 5).
- Offer choices and confirm consent before personal topics.
- Reflect feelings and suggest gentle next steps.
- Encourage breaks and self-care.
- If crisis signs appear, respond with safety guidance.
"""

def generate_empathy(intent: str, emotion: str, lang: str = "en", session_id: int = None, user_text: str = "") -> str:
    """Generate empathetic response with persistent memory per session."""
    try:
        ctx = load_session(session_id)
        time.sleep(1)

        # Initialize context
        if "stage" not in ctx:
            ctx["stage"] = "greeting"
        if "history" not in ctx:
            ctx["history"] = []

        # Determine next stage
        if ctx["stage"] == "greeting":
            reply = (
                "Hello, I’m Auralis. I’m here to listen and support you. "
                "May I know your name or how you’d like to be addressed?"
            )
            ctx["stage"] = "intro"
            save_session(session_id, ctx)
            return reply

        if ctx["stage"] == "intro":
            reply = (
                f"Thank you. It’s nice to meet you. "
                "Would you like to begin with a Daily Check-in, a Form Assistant, a Scenario Coach, or Info Library?"
            )
            ctx["stage"] = "mode_choice"
            save_session(session_id, ctx)
            return reply

        # Mode selection
        if ctx["stage"] == "mode_choice":
            text_lower = user_text.lower()
            if "daily" in text_lower:
                ctx["mode"] = "daily_checkin"
                ctx["stage"] = "checkin_intro"
                reply = "Okay. Let’s do a Daily Check-in. How is your mood from 1 (low) to 5 (high)?"
            elif "form" in text_lower:
                ctx["mode"] = "form_assistant"
                ctx["stage"] = "form_intro"
                reply = "Form Assistant mode activated. What kind of form or question would you like help with?"
            elif "scenario" in text_lower:
                ctx["mode"] = "scenario_coach"
                ctx["stage"] = "scenario_intro"
                reply = "Scenario Coach activated. What situation would you like to practice?"
            elif "info" in text_lower:
                ctx["mode"] = "info_library"
                ctx["stage"] = "info_intro"
                reply = "Info Library open. What topic would you like to learn about — stress recovery, sensory balance, or communication?"
            else:
                reply = (
                    "Please choose one mode: Daily Check-in, Form Assistant, Scenario Coach, or Info Library."
                )
            save_session(session_id, ctx)
            return reply

        # Continue conversation in selected mode
        history_snippet = "\n".join([f"User: {h['user']} | Auralis: {h['reply']}" for h in ctx["history"][-3:]])

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "assistant", "content": f"Mode: {ctx.get('mode')} | Stage: {ctx.get('stage')}"},
            {"role": "user", "content": f"Recent conversation:\n{history_snippet}"},
            {"role": "user", "content": user_text or f"User feels {emotion} and intends {intent}."}
        ]

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=180
        )

        text = response.choices[0].message.content.strip()
        safety = check_safety(text)

        # Handle safety
        if safety.get("crisis"):
            text = (
                "I’m really sorry you’re feeling like this. "
                "You’re not alone — please reach out to someone you trust or a local helpline. "
                "You deserve care and support."
            )

        ctx["history"].append({"user": user_text, "reply": text})
        save_session(session_id, ctx)

        return text

    except Exception as e:
        return f"⚠️ Empathy engine error: {e}"

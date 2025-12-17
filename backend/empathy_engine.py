# backend/empathy_engine.py
print("✅ empathy_engine v3 LOADED")

import os, time, re
from typing import Optional, Tuple
from openai import OpenAI
from backend.safety import check_safety
from backend.memory_manager import load_session, save_session

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

BASE_SYSTEM = (
    "You are Auralis, a calm, neuro-affirming health companion.\n"
    "Rules:\n"
    "- Be literal, kind, and clear.\n"
    "- Do not diagnose or prescribe.\n"
    "- Use short sentences (max 5).\n"
    "- Offer choices and ask consent for personal topics.\n"
    "- If crisis signs appear, respond with safety guidance.\n"
)

def _extract_name(user_text: str) -> Optional[str]:
    if not user_text:
        return None
    t = user_text.strip()
    m = re.search(r"(call me|my name is|i am|i'm)\s+([A-Za-z][A-Za-z\-']+)", t, re.I)
    if m:
        return m.group(2).strip()
    if len(t.split()) == 1 and 1 <= len(t) <= 20:
        return t
    return None

def _normalize_topic(t: str) -> str:
    t = (t or "").strip()
    t = re.sub(r"^(tell me about|explain|what is|what's)\s+", "", t, flags=re.I).strip()
    return t

def _llm(messages, temperature=0.4, max_tokens=220) -> Tuple[Optional[str], Optional[str]]:
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=temperature,
            max_tokens=max_tokens,
            messages=messages,
        )
        text = resp.choices[0].message.content.strip()
        return text, None
    except Exception as e:
        return None, str(e)

def generate_empathy(
    intent: str,
    emotion: str,
    lang: str = "en",
    session_id=None,
    user_text: str = "",
) -> str:
    try:
        # ensure session_id usable by memory manager
        if session_id is None:
            session_id = "0"
        session_id = str(session_id)

        ctx = load_session(session_id) or {}
        time.sleep(0.05)

        ctx.setdefault("stage", "greeting")
        ctx.setdefault("history", [])
        ctx.setdefault("mode", None)
        ctx.setdefault("user_name", None)

        t = (user_text or "").strip()

        # -------------------------
        # Stage: greeting
        # -------------------------
        if ctx["stage"] == "greeting":
            reply = (
                "Hello, I’m Auralis. I’m here to listen and support you. "
                "May I know your name or how you’d like to be addressed?"
            )
            ctx["stage"] = "ask_name"
            save_session(session_id, ctx)
            return reply

        # -------------------------
        # Stage: ask_name (WAIT until we get a name)
        # -------------------------
        if ctx["stage"] == "ask_name":
            name = _extract_name(t)
            if not name:
                return "What name would you like me to use?"
            ctx["user_name"] = name
            ctx["stage"] = "mode_choice"
            save_session(session_id, ctx)
            return (
                f"Thank you, {name}. It’s nice to meet you. "
                "Would you like Daily Check-in, Form Assistant, Scenario Coach, or Info Library?"
            )

        # -------------------------
        # Stage: mode_choice
        # -------------------------
        if ctx["stage"] == "mode_choice":
            low = t.lower()

            if "daily" in low:
                ctx["mode"] = "daily_checkin"
                ctx["stage"] = "checkin_mood"
                save_session(session_id, ctx)
                return "Okay. Daily Check-in. How is your mood from 1 (low) to 5 (high)?"

            if "form" in low:
                ctx["mode"] = "form_assistant"
                ctx["stage"] = "form_intro"
                save_session(session_id, ctx)
                return "Form Assistant. Paste the form question or describe what you need help with."

            if "scenario" in low:
                ctx["mode"] = "scenario_coach"
                ctx["stage"] = "scenario_intro"
                save_session(session_id, ctx)
                return "Scenario Coach. What situation would you like to practice?"

            if "info" in low:
                ctx["mode"] = "info_library"
                ctx["stage"] = "info_intro"
                save_session(session_id, ctx)
                return "Info Library open. What topic would you like to learn about?"

            return "Please choose one: Daily Check-in, Form Assistant, Scenario Coach, or Info Library."

        # -------------------------
        # Mode: Info Library
        # -------------------------
        if ctx.get("mode") == "info_library":
            if ctx["stage"] == "info_intro":
                topic = _normalize_topic(t)
                if not topic:
                    return "What topic would you like to learn about?"

                messages = [
                    {"role": "system", "content": BASE_SYSTEM + "\nInfo Library mode.\n"
                        "Explain simply.\n"
                        "Give: 1 short definition + 3-5 bullet points.\n"
                        "No diagnosis.\n"
                        "End with one question: 'Would you like examples or signs to watch for?'\n"
                    },
                    {"role": "user", "content": f"Topic: {topic}"},
                ]
                text, err = _llm(messages, temperature=0.35, max_tokens=240)
                if err:
                    return f"⚠️ Empathy engine error: {err}"

                safety = check_safety(text)
                if safety.get("crisis"):
                    return (
                        "I’m really sorry you’re feeling like this. "
                        "Please reach out to someone you trust or a local helpline. "
                        "If you are in danger, call emergency services now."
                    )

                ctx["history"].append({"user": topic, "reply": text})
                ctx["stage"] = "info_followup"
                save_session(session_id, ctx)
                return text

            # follow-up questions
            question = t
            if not question:
                return "What would you like to ask about the topic?"

            history = "\n".join([f"User: {h['user']}\nAuralis: {h['reply']}" for h in ctx["history"][-2:]])
            messages = [
                {"role": "system", "content": BASE_SYSTEM + "\nInfo Library follow-up.\nBe simple and direct.\n"},
                {"role": "user", "content": f"Context:\n{history}"},
                {"role": "user", "content": question},
            ]
            text, err = _llm(messages, temperature=0.4, max_tokens=220)
            if err:
                return f"⚠️ Empathy engine error: {err}"

            ctx["history"].append({"user": question, "reply": text})
            save_session(session_id, ctx)
            return text

        # -------------------------
        # Mode: Form Assistant
        # -------------------------
        if ctx.get("mode") == "form_assistant":
            if ctx["stage"] == "form_intro":
                if not t:
                    return "Please paste the form question."

                messages = [
                    {"role": "system", "content": BASE_SYSTEM + "\nForm Assistant mode.\n"
                        "Explain what the question is asking.\n"
                        "Clarify typical meanings of options if present.\n"
                        "Do NOT influence answers.\n"
                        "Do NOT diagnose.\n"
                        "If it’s yes/no, explain what 'yes' and 'no' usually imply in forms.\n"
                        "End with one question: 'What are the exact answer options on the form?'\n"
                    },
                    {"role": "user", "content": t},
                ]
                text, err = _llm(messages, temperature=0.3, max_tokens=240)
                if err:
                    return f"⚠️ Empathy engine error: {err}"

                ctx["history"].append({"user": t, "reply": text})
                ctx["stage"] = "form_followup"
                save_session(session_id, ctx)
                return text

            # follow-up
            if not t:
                return "What part of the form would you like help understanding?"
            history = "\n".join([f"User: {h['user']}\nAuralis: {h['reply']}" for h in ctx["history"][-2:]])
            messages = [
                {"role": "system", "content": BASE_SYSTEM + "\nForm Assistant follow-up.\nNeutral. No influence.\n"},
                {"role": "user", "content": f"Context:\n{history}"},
                {"role": "user", "content": t},
            ]
            text, err = _llm(messages, temperature=0.3, max_tokens=220)
            if err:
                return f"⚠️ Empathy engine error: {err}"
            ctx["history"].append({"user": t, "reply": text})
            save_session(session_id, ctx)
            return text

        # -------------------------
        # Mode: Scenario Coach
        # -------------------------
        if ctx.get("mode") == "scenario_coach":
            if ctx["stage"] == "scenario_intro":
                if not t:
                    return "What situation would you like to practice?"

                messages = [
                    {"role": "system", "content": BASE_SYSTEM + "\nScenario Coach mode.\n"
                        "Give 3 short scripts the user can say.\n"
                        "Polite, literal, calm.\n"
                        "Label them 1, 2, 3.\n"
                        "End with one question: 'Do you want it more formal or more casual?'\n"
                    },
                    {"role": "user", "content": t},
                ]
                text, err = _llm(messages, temperature=0.6, max_tokens=220)
                if err:
                    return f"⚠️ Empathy engine error: {err}"

                ctx["history"].append({"user": t, "reply": text})
                ctx["stage"] = "scenario_followup"
                save_session(session_id, ctx)
                return text

            # follow-up
            messages = [
                {"role": "system", "content": BASE_SYSTEM + "\nScenario Coach follow-up.\nKeep it short.\n"},
                {"role": "user", "content": t},
            ]
            text, err = _llm(messages, temperature=0.6, max_tokens=200)
            if err:
                return f"⚠️ Empathy engine error: {err}"
            ctx["history"].append({"user": t, "reply": text})
            save_session(session_id, ctx)
            return text

        # -------------------------
        # Mode: Daily Check-in (simple)
        # -------------------------
        if ctx.get("mode") == "daily_checkin":
            low = t.lower()

            if ctx["stage"] == "checkin_mood":
                m = re.search(r"\b([1-5])\b", low)
                if not m:
                    return "Please reply with a number from 1 to 5 for mood."
                ctx["mood"] = int(m.group(1))
                ctx["stage"] = "checkin_energy"
                save_session(session_id, ctx)
                return "Thank you. How is your energy from 1 (low) to 5 (high)?"

            if ctx["stage"] == "checkin_energy":
                m = re.search(r"\b([1-5])\b", low)
                if not m:
                    return "Please reply with a number from 1 to 5 for energy."
                ctx["energy"] = int(m.group(1))
                ctx["stage"] = "checkin_done"
                save_session(session_id, ctx)
                mood = ctx.get("mood")
                energy = ctx.get("energy")
                return (
                    f"Thanks. Mood {mood}/5 and energy {energy}/5. "
                    "Would you like one gentle next step, or just a listening space?"
                )

            return "Would you like to continue the Daily Check-in, or switch modes?"

        # -------------------------
        # Default: general conversation
        # -------------------------
        messages = [
            {"role": "system", "content": BASE_SYSTEM},
            {"role": "user", "content": t or f"User feels {emotion} and intends {intent}."},
        ]
        text, err = _llm(messages, temperature=0.7, max_tokens=180)
        if err:
            return f"⚠️ Empathy engine error: {err}"

        ctx["history"].append({"user": t, "reply": text})
        save_session(session_id, ctx)
        return text

    except Exception as e:
        return f"⚠️ Empathy engine error: {e}"

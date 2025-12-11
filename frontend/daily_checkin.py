# frontend/daily_checkin.py
import streamlit as st
import requests
import os, tempfile, time
from openai import OpenAI
from dotenv import load_dotenv
from playsound import playsound

# ---------------------------------------------------------
# 🌿 Setup
# ---------------------------------------------------------
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Auralis Daily Check-in", page_icon="🌤️", layout="centered")

# ---------------------------------------------------------
# 🎨 Style
# ---------------------------------------------------------
st.markdown("""
<style>
body { font-family: 'Poppins', sans-serif; }
.big-title { font-size: 2rem; text-align:center; color:#155b44; margin-bottom: 0.5em; }
.slider-box {
  background-color: #e8f6ef;
  padding: 1em 1.5em;
  border-radius: 1em;
  box-shadow: 0 0 10px rgba(0,0,0,0.1);
  margin-bottom: 1.5em;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 🎧 Voice helper
# ---------------------------------------------------------
def speak(text: str):
    if not text:
        return
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            response = client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice="verse",
                input=text
            )
            tmp.write(response.read())
            tmp.flush()
            playsound(tmp.name)
    except Exception as e:
        st.warning(f"🎧 Voice error: {e}")

# ---------------------------------------------------------
# 🌤️ Daily Check-in UI
# ---------------------------------------------------------
st.markdown("<div class='big-title'>🌤️ Auralis — Daily Check-in</div>", unsafe_allow_html=True)
st.write("Let’s take a moment to see how you’re doing today.")

mood = st.slider("Mood", 0, 10, 5, help="How are you feeling emotionally?")
energy = st.slider("Energy", 0, 10, 5, help="How much energy do you have right now?")
sensory = st.slider("Sensory Load", 0, 10, 5, help="How overwhelmed do your senses feel?")
notes = st.text_area("Anything you’d like to share?", placeholder="You can tell me about your day...")

if st.button("💬 Reflect with Auralis"):
    st.info("Thinking with empathy...")
    user_summary = (
        f"My mood is {mood}/10, my energy is {energy}/10, "
        f"and my sensory load is {sensory}/10. Notes: {notes}"
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.6,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Auralis, a gentle, neuro-affirming AI health companion. "
                        "You help users reflect on their wellbeing. "
                        "Never diagnose or prescribe. "
                        "Use short, literal sentences. Be calm and validating."
                    ),
                },
                {"role": "user", "content": user_summary},
            ],
        )

        reply = response.choices[0].message.content.strip()

        # 🎧 Speak + Display
        st.success(reply)
        speak(reply)

        # Optionally log to backend
        try:
            requests.post(
                f"{BACKEND_URL}/converse",
                json={
                    "session_id": 1,
                    "user_text": user_summary,
                    "lang": "en",
                    "user_name": "User",
                },
            )
        except Exception:
            pass

    except Exception as e:
        st.error(f"⚠️ Reflection error: {e}")

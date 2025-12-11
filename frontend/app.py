# frontend/app.py
import streamlit as st
import requests
import speech_recognition as sr
import os, tempfile, hashlib
from openai import OpenAI
from dotenv import load_dotenv
from pydub import AudioSegment
from pydub.playback import play

# ---------------------------------------------------------
# 🌿 Load Environment Variables
# ---------------------------------------------------------
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    st.error("❌ OPENAI_API_KEY not found. Please check your .env file.")
else:
    st.sidebar.success("✅ OpenAI key loaded successfully!")

client = OpenAI(api_key=api_key)
BACKEND_URL = "http://127.0.0.1:8000"
LOGO_URL = "https://i.imgur.com/N5fss9s.png"

st.set_page_config(page_title="Auralis Health", page_icon="🩺", layout="centered")

# ---------------------------------------------------------
# 🎨 STYLE
# ---------------------------------------------------------
st.markdown("""
<style>
html, body, [class*="css"] {
  font-family: 'Poppins', sans-serif;
  background: linear-gradient(180deg, #f9fdfb 0%, #e6f7ee 100%);
  color:#1b4332;
}
.auralis-header { text-align:center; margin-bottom:16px; }
.auralis-header img {
  width: 90px; height: 90px; border-radius: 50%;
  box-shadow: 0 0 20px rgba(72,182,148,0.4);
}
.auralis-title { color:#155b44; font-weight:600; font-size:1.5rem; margin-top:8px; }
.bubble-ai {
  background:#e8f6ef; padding:12px 16px; border-radius:12px;
  margin:6px 0; width:fit-content;
}
.bubble-user {
  background:#d4edda; padding:12px 16px; border-radius:12px;
  margin:6px 0; width:fit-content; margin-left:auto;
}
.listen { text-align:center; color:#2d6a4f; font-size:.95rem; opacity:.9; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# ⚙️ Session State
# ---------------------------------------------------------
st.session_state.setdefault("session_id", None)
st.session_state.setdefault("messages", [])
st.session_state.setdefault("mode", "voice_text")
st.session_state.setdefault("voice_cache", {})

# ---------------------------------------------------------
# 🧭 SIDEBAR SETTINGS
# ---------------------------------------------------------
st.sidebar.header("🧩 Auralis Settings")
language = st.sidebar.selectbox("Language", ["English", "Finnish", "Swedish"])
lang_code = {"English": "en", "Finnish": "fi", "Swedish": "sv"}[language]

interaction_mode = st.sidebar.radio("Interaction Mode", ["Voice + Text", "Text only"], index=0)
st.session_state.mode = "voice_text" if interaction_mode == "Voice + Text" else "text_only"

st.sidebar.markdown("### 🌿 Auralis Mode")
user_mode = st.sidebar.selectbox(
    "Select mode:",
    ["🗣️ Conversation", "🌤️ Daily Check-in", "🎭 Scenario Coach", "📚 Info Library"]
)

st.sidebar.image(LOGO_URL, caption="Auralis Health", width=120)
st.sidebar.markdown("---")

# ---------------------------------------------------------
# 🎧 TTS with PyDub + FFmpeg + caching
# ---------------------------------------------------------
def speak(text: str, voice: str = "verse"):
    """Speak text aloud using OpenAI’s neural TTS (PyDub + FFmpeg + cache)."""
    if not text or not text.strip():
        return
    try:
        # Cache hash to prevent regenerating the same text audio
        cache_key = hashlib.md5(text.encode()).hexdigest()
        cache_dir = os.path.join(tempfile.gettempdir(), "auralis_tts")
        os.makedirs(cache_dir, exist_ok=True)
        audio_path = os.path.join(cache_dir, f"{cache_key}.mp3")

        # Generate only if not cached
        if not os.path.exists(audio_path):
            response = client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice=voice,
                input=text.strip()
            )
            with open(audio_path, "wb") as f:
                f.write(response.read())

        # ✅ Play from cache via PyDub
        sound = AudioSegment.from_file(audio_path, format="mp3")
        play(sound)

    except Exception as e:
        st.warning(f"🎧 Voice playback error: {e}")

# ---------------------------------------------------------
# 🌤️ DAILY CHECK-IN
# ---------------------------------------------------------
def run_daily_checkin():
    st.markdown("## 🌤️ Daily Check-in")
    st.write("Let’s take a moment to see how you’re doing today.")
    mood = st.slider("Mood", 0, 10, 5)
    energy = st.slider("Energy", 0, 10, 5)
    sensory = st.slider("Sensory Load", 0, 10, 5)
    notes = st.text_area("Anything you’d like to share?", placeholder="You can tell me about your day...")

    if st.button("💬 Reflect with Auralis"):
        st.info("Thinking with empathy...")
        summary = f"My mood is {mood}/10, energy {energy}/10, sensory load {sensory}/10. Notes: {notes}"

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                temperature=0.6,
                messages=[
                    {"role": "system", "content": (
                        "You are Auralis, a calm, neuro-affirming AI health companion. "
                        "Reflect kindly without diagnosing or advising. Use short sentences."
                    )},
                    {"role": "user", "content": summary},
                ]
            )
            reply = response.choices[0].message.content.strip()
            st.success(reply)
            if st.session_state.mode == "voice_text":
                speak(reply)
        except Exception as e:
            st.error(f"⚠️ Reflection error: {e}")

# ---------------------------------------------------------
# 🎭 SCENARIO COACH
# ---------------------------------------------------------
def run_scenario_coach():
    st.markdown("## 🎭 Scenario Coach")
    st.write("Choose a situation, and I’ll help you find words for it.")
    scenario = st.selectbox("Select scenario:", [
        "Calling a doctor",
        "Talking to a teacher",
        "Managing a sensory overload",
        "Asking for help at work"
    ])
    if st.button("✨ Get script"):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                temperature=0.7,
                messages=[
                    {"role": "system", "content": (
                        "You are Auralis, a neuro-affirming assistant. "
                        "Provide three polite but clear ways the user could speak in the scenario. "
                        "Keep them short, literal, and calm."
                    )},
                    {"role": "user", "content": scenario},
                ]
            )
            reply = response.choices[0].message.content.strip()
            st.info(reply)
            if st.session_state.mode == "voice_text":
                speak(reply)
        except Exception as e:
            st.warning(f"⚠️ Scenario coach error: {e}")

# ---------------------------------------------------------
# 📚 INFO LIBRARY
# ---------------------------------------------------------
def run_info_library():
    st.markdown("## 📚 Info Library")
    topic = st.text_input("What would you like to learn about?")
    if st.button("🔍 Explain"):
        if not topic.strip():
            st.warning("Please enter a topic.")
        else:
            try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    temperature=0.5,
                    messages=[
                        {"role": "system", "content": (
                            "You are Auralis, an empathetic explainer. "
                            "Give a short, literal explanation. Avoid metaphors or complexity."
                        )},
                        {"role": "user", "content": f"Explain {topic}"},
                    ]
                )
                reply = response.choices[0].message.content.strip()
                st.info(reply)
                if st.session_state.mode == "voice_text":
                    speak(reply)
            except Exception as e:
                st.warning(f"⚠️ Info library error: {e}")

# ---------------------------------------------------------
# 🗣️ CONVERSATION MODE
# ---------------------------------------------------------
def run_conversation():
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("🚀 Start Conversation"):
            out = requests.post(f"{BACKEND_URL}/converse", json={"user_text": "hello"})
            reply = out.json().get("reply_text", "Hello, I’m Auralis. How are you feeling today?")
            st.session_state.messages = [("ai", reply)]
            if st.session_state.mode == "voice_text":
                speak(reply)

    with col2:
        if st.button("🔁 Repeat") and st.session_state.messages:
            speak(st.session_state.messages[-1][1])

    with col3:
        if st.button("⏸ Pause"):
            msg = "That’s alright. I’ll be here when you’re ready."
            st.session_state.messages.append(("ai", msg))
            speak(msg)

    st.markdown("---")

    for who, msg in st.session_state.messages:
        css = "bubble-ai" if who == "ai" else "bubble-user"
        name = "Auralis" if who == "ai" else "You"
        st.markdown(f"<div class='{css}'><strong>{name}:</strong> {msg}</div>", unsafe_allow_html=True)

    user_text = st.text_input("💬 Type your message here", key="text_input")
    if st.button("Send") and user_text:
        st.session_state.messages.append(("user", user_text))
        out = requests.post(f"{BACKEND_URL}/converse", json={"user_text": user_text})
        reply = out.json().get("reply_text", "I’m here to listen.")
        st.session_state.messages.append(("ai", reply))
        if st.session_state.mode == "voice_text":
            speak(reply)
        st.rerun()

# ---------------------------------------------------------
# 🚀 RUN MODE
# ---------------------------------------------------------
st.markdown(f"""
<div class='auralis-header'>
  <img src="{LOGO_URL}" alt="Auralis Logo"/>
  <div class='auralis-title'>Auralis Health — Empathetic AI Companion</div>
</div>
""", unsafe_allow_html=True)

if "Conversation" in user_mode:
    run_conversation()
elif "Daily Check-in" in user_mode:
    run_daily_checkin()
elif "Scenario Coach" in user_mode:
    run_scenario_coach()
else:
    run_info_library()

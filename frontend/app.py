# frontend/app.py
import os
import tempfile
import hashlib
import requests
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from streamlit_mic_recorder import mic_recorder

# ---------------------------------------------------------
# 🌿 Load Environment Variables
# ---------------------------------------------------------
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
LOGO_URL = "https://i.imgur.com/N5fss9s.png"

st.set_page_config(page_title="Auralis Health", page_icon="🩺", layout="centered")

if not api_key:
    st.error("❌ OPENAI_API_KEY not found. Please check your .env file.")
    st.stop()

client = OpenAI(api_key=api_key)

# ---------------------------------------------------------
# 🎨 STYLE
# ---------------------------------------------------------
st.markdown(
    """
<style>
html, body, [class*="css"] {
  font-family: 'Poppins', sans-serif;
  background: #0b0f14;
  color:#e9f5ef;
}
.auralis-header { text-align:center; margin-bottom:16px; }
.auralis-header img {
  width: 90px; height: 90px; border-radius: 50%;
  box-shadow: 0 0 20px rgba(72,182,148,0.35);
}
.auralis-title { color:#7fe0bd; font-weight:650; font-size:1.5rem; margin-top:8px; }

.bubble-ai {
  background:#e8f6ef;
  color:#0b2e22;
  padding:12px 16px;
  border-radius:12px;
  margin:8px 0;
  width:fit-content;
  max-width:90%;
  line-height:1.45;
  word-wrap:break-word;
  overflow-wrap:anywhere;
}

.bubble-user {
  background:#d4edda;
  color:#0b2e22;
  padding:12px 16px;
  border-radius:12px;
  margin:8px 0;
  width:fit-content;
  margin-left:auto;
  max-width:90%;
  line-height:1.45;
  word-wrap:break-word;
  overflow-wrap:anywhere;
}

.small-note { font-size:0.9rem; opacity:0.85; }
.card {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  padding: 14px 14px;
  border-radius: 14px;
}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# ⚙️ Session State
# ---------------------------------------------------------
st.session_state.setdefault("messages", [])          # [("user"/"ai", text)]
st.session_state.setdefault("mode", "voice_text")   # voice_text | text_only
st.session_state.setdefault("session_id", None)     # backend session id
st.session_state.setdefault("last_audio_hash", None)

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
    [
        "🗣️ Conversation",
        "📝 Form Assistant (AQ-10)",
        "📚 Info Library",
        "🎭 Scenario Coach",
    ],
)

st.sidebar.image(LOGO_URL, caption="Auralis Health", width=120)
st.sidebar.markdown("---")

# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def backend_alive() -> bool:
    try:
        r = requests.get(f"{BACKEND_URL}/", timeout=5)
        return r.status_code == 200
    except Exception:
        return False

def ensure_backend_session():
    """
    Make sure st.session_state.session_id exists.
    This avoids the Form Assistant failing when session_id is None.
    """
    if st.session_state.session_id is None:
        _ = call_backend("hello")  # create session
        # We do NOT push this reply into UI automatically to avoid confusion.

def call_backend(user_text: str) -> str:
    """POST /converse and keep session_id in sync."""
    payload = {
        "session_id": st.session_state.session_id,
        "user_text": user_text,
        "lang": lang_code,
    }
    r = requests.post(f"{BACKEND_URL}/converse", json=payload, timeout=45)
    r.raise_for_status()
    data = r.json()
    st.session_state.session_id = data.get("session_id", st.session_state.session_id)
    return (data.get("reply_text", "") or "").strip()

def speak(text: str, voice: str = "verse"):
    """TTS -> play in browser using st.audio."""
    if st.session_state.mode != "voice_text":
        return
    if not text or not text.strip():
        return

    try:
        cache_key = hashlib.md5(text.strip().encode("utf-8")).hexdigest()
        cache_dir = os.path.join(tempfile.gettempdir(), "auralis_tts")
        os.makedirs(cache_dir, exist_ok=True)
        audio_path = os.path.join(cache_dir, f"{cache_key}.mp3")

        if not os.path.exists(audio_path):
            resp = client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice=voice,
                input=text.strip(),
            )
            with open(audio_path, "wb") as f:
                f.write(resp.read())

        with open(audio_path, "rb") as f:
            st.audio(f.read(), format="audio/mp3")
    except Exception as e:
        st.warning(f"🎧 TTS error: {e}")

def transcribe_audio_bytes(audio_bytes: bytes) -> str:
    """STT: recorded audio -> text."""
    if not audio_bytes:
        return ""
    tmp_path = os.path.join(tempfile.gettempdir(), "auralis_input.wav")
    with open(tmp_path, "wb") as f:
        f.write(audio_bytes)

    with open(tmp_path, "rb") as f:
        tr = client.audio.transcriptions.create(
            model="gpt-4o-mini-transcribe",
            file=f,
        )
    return (getattr(tr, "text", "") or "").strip()

def render_history():
    for who, msg in st.session_state.messages:
        css = "bubble-ai" if who == "ai" else "bubble-user"
        name = "Auralis" if who == "ai" else "You"
        st.markdown(f"<div class='{css}'><strong>{name}:</strong> {msg}</div>", unsafe_allow_html=True)

def chat_input_box(label="💬 Type your message here"):
    """Chat input that clears safely."""
    with st.form("chat_form", clear_on_submit=True):
        user_text = st.text_input(label, placeholder="Type and press Enter…")
        submitted = st.form_submit_button("Send")
    return submitted, user_text

# ---------------------------------------------------------
# Header
# ---------------------------------------------------------
st.markdown(
    f"""
<div class='auralis-header'>
  <img src="{LOGO_URL}" alt="Auralis Logo"/>
  <div class='auralis-title'>Auralis Health — Empathetic AI Companion</div>
</div>
""",
    unsafe_allow_html=True,
)

if not backend_alive():
    st.error("❌ Backend is not running. Start it with: uvicorn backend.main:app --reload")
    st.stop()

# ---------------------------------------------------------
# 🗣️ Chat Mode (Conversation / Info / Scenario)
# ---------------------------------------------------------
def run_chat_mode(mode_hint: str | None = None):
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        if st.button("🚀 Start Conversation"):
            st.session_state.session_id = None
            st.session_state.messages = []
            try:
                reply = call_backend("hello")
            except Exception:
                reply = "Hello, I’m Auralis. I’m here to listen. How are you feeling today?"
            if reply:
                st.session_state.messages.append(("ai", reply))
                speak(reply)
            st.rerun()

    with col2:
        if st.button("🔁 Repeat") and st.session_state.messages:
            last_ai = next((m for w, m in reversed(st.session_state.messages) if w == "ai"), None)
            if last_ai:
                speak(last_ai)

    with col3:
        if st.button("⏸ Pause"):
            msg = "That’s alright. I’ll be here when you’re ready."
            st.session_state.messages.append(("ai", msg))
            speak(msg)
            st.rerun()

    st.markdown("---")

    # Voice input
    if st.session_state.mode == "voice_text":
        st.markdown("### 🎤 Speak (optional)")
        st.markdown("<div class='small-note'>Press record, speak, then stop. I will listen.</div>", unsafe_allow_html=True)

        audio = mic_recorder(
            start_prompt="🎙️ Start recording",
            stop_prompt="⏹ Stop",
            just_once=True,
            use_container_width=True,
        )

        if audio and audio.get("bytes"):
            audio_hash = hashlib.md5(audio["bytes"]).hexdigest()
            if audio_hash != st.session_state.last_audio_hash:
                st.session_state.last_audio_hash = audio_hash

                with st.spinner("Transcribing..."):
                    try:
                        spoken_text = transcribe_audio_bytes(audio["bytes"])
                    except Exception as e:
                        st.error(f"⚠️ STT error: {e}")
                        spoken_text = ""

                if spoken_text.strip():
                    # If user selected a mode, send a hint once (no UI spam)
                    if mode_hint:
                        try:
                            ensure_backend_session()
                            call_backend(mode_hint)
                        except Exception:
                            pass

                    st.session_state.messages.append(("user", spoken_text))
                    try:
                        reply = call_backend(spoken_text)
                    except Exception:
                        reply = "I’m here with you. If you want, you can say that again in a different way."
                    if reply:
                        st.session_state.messages.append(("ai", reply))
                        speak(reply)
                    st.rerun()

    # History
    render_history()

    # Text input
    submitted, user_text = chat_input_box()
    if submitted and user_text.strip():
        # If user selected a mode, send a hint once (no UI spam)
        if mode_hint:
            try:
                ensure_backend_session()
                call_backend(mode_hint)
            except Exception:
                pass

        st.session_state.messages.append(("user", user_text.strip()))
        try:
            reply = call_backend(user_text.strip())
        except Exception:
            reply = "I’m here with you. If you want, you can say that again in a different way."
        if reply:
            st.session_state.messages.append(("ai", reply))
            speak(reply)
        st.rerun()

# ---------------------------------------------------------
# 📝 Form Assistant (AQ-10)
# ---------------------------------------------------------
def run_form_assistant():
    st.markdown("## 📝 Form Assistant (AQ-10)")
    st.caption("This is a short questionnaire demo. Auralis will not diagnose you.")

    # ✅ Make sure session exists for saving
    try:
        ensure_backend_session()
    except Exception:
        st.error("Failed to create a backend session. Is backend running correctly?")
        return

    # Fetch questions
    FORM_GET_URL = f"{BACKEND_URL}/forms/aq"
    try:
        r = requests.get(FORM_GET_URL, timeout=15)
        r.raise_for_status()
        form = r.json()
    except Exception as e:
        st.error(f"Failed to load questionnaire: {e}")
        st.info("Your backend must have GET /forms/aq. Check forms_routes.py and main.py include_router.")
        return

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.write(f"**Form:** {form.get('form_name', 'AQ')}")
    st.markdown("</div>", unsafe_allow_html=True)

    questions = form.get("questions", [])
    options = form.get("options", ["Definitely agree", "Slightly agree", "Slightly disagree", "Definitely disagree"])

    if not questions:
        st.warning("No questions received from backend.")
        return

    answers = {}
    st.markdown("### Questions")
    for q in questions:
        qid = str(q.get("id"))
        qtext = q.get("text", "")
        answers[qid] = st.radio(qtext, options, key=f"aq_{qid}")

    if st.button("✅ Submit AQ-10"):
        # ✅ IMPORTANT: match backend SubmitFormIn EXACTLY (no extra keys like lang)
        payload = {
            "session_id": int(st.session_state.session_id),
            "form_name": form.get("form_name", "AQ"),
            "answers": answers,
        }
        try:
            s = requests.post(f"{BACKEND_URL}/forms/submit", json=payload, timeout=15)
            s.raise_for_status()
            st.success("✅ Responses saved. Thank you.")
        except Exception as e:
            st.error(f"Failed to submit: {e}")

# ---------------------------------------------------------
# 📚 Info Library
# ---------------------------------------------------------
def run_info_library():
    st.markdown("## 📚 Info Library")
    st.caption("Ask for a topic. Auralis will explain simply.")
    run_chat_mode(mode_hint="info")

# ---------------------------------------------------------
# 🎭 Scenario Coach
# ---------------------------------------------------------
def run_scenario_coach():
    st.markdown("## 🎭 Scenario Coach")
    st.caption("Tell me a situation. Auralis will give short scripts.")
    run_chat_mode(mode_hint="scenario")

# ---------------------------------------------------------
# Router
# ---------------------------------------------------------
if user_mode.startswith("📝"):
    run_form_assistant()
elif user_mode.startswith("📚"):
    run_info_library()
elif user_mode.startswith("🎭"):
    run_scenario_coach()
else:
    run_chat_mode()

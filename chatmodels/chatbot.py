import io
import os
import time
from pathlib import Path

import streamlit as st
from dotenv import dotenv_values

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage


# ==========================================
# 1. CONFIGURATION
# ==========================================

# .env ko kai jagah dhundhte hain: app.py ka folder, uska parent, grandparent, aur current working folder
THIS_DIR = Path(__file__).resolve().parent
ENV_CANDIDATES = [
    THIS_DIR / ".env",
    THIS_DIR.parent / ".env",
    THIS_DIR.parent.parent / ".env",
    Path.cwd() / ".env",
]


def read_env_file(path: Path) -> dict:
    """.env ko UTF-8 / UTF-8-BOM / UTF-16 kisi bhi encoding me padhta hai."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeError:
            continue
    else:
        return {}
    values = dotenv_values(stream=io.StringIO(text))
    # naam ke aas-paas ke spaces / invisible characters hatao
    return {k.strip().lstrip("\ufeff"): (v or "") for k, v in values.items()}


LOADED_ENV = None
ENV_VARS = {}
for _env in ENV_CANDIDATES:
    if _env.exists():
        LOADED_ENV = _env
        ENV_VARS = read_env_file(_env)
        break


KEY_NAMES = ("GOOGLE_API_KEY", "GEMINI_API_KEY")


def find_api_key() -> str:
    """GOOGLE_API_KEY / GEMINI_API_KEY dhundho; na mile to naam me GEMINI ya GOOGLE wala variable lo."""
    key = ""
    for name in KEY_NAMES:
        key = ENV_VARS.get(name) or os.getenv(name) or ""
        if key:
            break
    if not key:
        for name, value in ENV_VARS.items():
            if value and any(w in name.upper() for w in ("GEMINI", "GOOGLE")):
                key = value
                break
    return key.strip().strip('"').strip("'")


st.set_page_config(
    page_title="My AI Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="auto",   # mobile par sidebar auto-collapse hoga
)


# ==========================================
# 2. CUSTOM CSS (responsive + full dark theme)
# ==========================================

CSS = """
<style>
:root {
    --bg: #0b1120;
    --panel: #111827;
    --card: #172238;
    --card-2: #131e32;
    --border: #293750;
    --text: #f8fafc;
    --muted: #a1a1aa;
    --accent: #a5b4fc;
    --primary: #5865df;
    --primary-hover: #7483ff;
}

/* ---------- Base: sab containers dark ---------- */
html, body, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background-color: var(--bg) !important;
    color: var(--text);
}

/* Top white bar fix */
[data-testid="stHeader"],
[data-testid="stToolbar"] {
    background: transparent !important;
}
[data-testid="stHeader"] * { color: var(--text) !important; }

/* Main container */
.block-container {
    max-width: 1050px;
    padding: 2rem 1.5rem 7rem 1.5rem;
}

/* ---------- Hero ---------- */
.hero { text-align: center; padding: 10px 10px 25px; }
.hero h1 {
    color: var(--accent);
    font-size: clamp(24px, 5vw, 40px);
    font-weight: 800;
    margin: 0 0 10px 0;
    padding: 0;
    line-height: 1.2;
}
.hero p { color: var(--muted); font-size: clamp(13px, 2vw, 15px); margin: 0; }
.online { color: #4ade80; font-size: 12px; margin-top: 14px; font-weight: bold; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background-color: var(--panel) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text); }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: var(--muted); }

/* ---------- Chat messages ---------- */
[data-testid="stChatMessage"] {
    background-color: var(--card) !important;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 15px;
    width: 100%;
}
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2,
[data-testid="stChatMessage"] h3,
[data-testid="stChatMessage"] h4 {
    color: var(--text) !important;
    line-height: 1.7;
    overflow-wrap: anywhere;
}
[data-testid="stChatMessage"] pre {
    max-width: 100%;
    overflow-x: auto;
    border-radius: 10px;
}
[data-testid="stChatMessage"] code { word-break: normal; }

/* ---------- Chat input (white box fix) ---------- */
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background-color: var(--bg) !important;
}
[data-testid="stChatInput"],
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] div[data-baseweb="textarea"],
[data-testid="stChatInput"] div[data-baseweb="base-input"] {
    background-color: var(--card) !important;
    border-radius: 15px !important;
}
[data-testid="stChatInput"] { border: 1px solid #6475ee !important; }
[data-testid="stChatInput"] textarea {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    caret-color: var(--accent) !important;
    background-color: transparent !important;
    font-size: 16px !important;   /* iPhone zoom avoid */
}
[data-testid="stChatInput"] textarea::placeholder {
    color: var(--muted) !important;
    -webkit-text-fill-color: var(--muted) !important;
}
[data-testid="stChatInputSubmitButton"] {
    background-color: var(--primary) !important;
    color: #fff !important;
    border-radius: 10px !important;
}
[data-testid="stChatInputSubmitButton"] svg { fill: #fff !important; }

/* ---------- Buttons ---------- */
.stButton > button {
    background-color: var(--primary);
    color: #fff;
    border: none;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 600;
    white-space: normal;
}
.stButton > button:hover {
    background-color: var(--primary-hover);
    color: #fff;
}
.stButton > button p { color: #fff !important; }

/* Suggestion buttons (main area) */
[data-testid="stMain"] .stButton > button {
    background-color: var(--card);
    border: 1px solid var(--border);
    text-align: left;
    justify-content: flex-start;
    min-height: 52px;
}
[data-testid="stMain"] .stButton > button:hover {
    border-color: var(--primary-hover);
    background-color: #1e2d4a;
}

/* ---------- Welcome card ---------- */
.welcome {
    text-align: center;
    padding: 35px 15px;
    background-color: var(--card-2);
    border: 1px solid var(--border);
    border-radius: 16px;
    margin: 10px 0 25px;
}
.welcome .emoji { font-size: 48px; }
.welcome h2 {
    color: #c7d2fe;
    font-size: clamp(20px, 3vw, 28px);
    margin: 10px 0;
    padding: 0;
}
.welcome p { color: var(--muted); line-height: 1.8; margin: 0 auto; max-width: 650px; }

/* ---------- Error / Info / Success boxes (readable) ---------- */
[data-testid="stAlert"],
[data-testid="stAlertContainer"] {
    background-color: #2a1520 !important;
    border: 1px solid #7f1d1d !important;
    border-radius: 12px !important;
}
[data-testid="stAlert"] *,
[data-testid="stAlertContainer"] * {
    color: #fecaca !important;
}
[data-testid="stAlert"] code,
[data-testid="stAlertContainer"] code {
    background-color: #3b1d2a !important;
    color: #fde68a !important;
}

/* Section heading */
[data-testid="stMain"] h3 { color: var(--text); }

/* ---------- Tablet ---------- */
@media screen and (max-width: 992px) {
    .block-container { padding: 1.5rem 1rem 6rem 1rem; }
}

/* ---------- Mobile ---------- */
@media screen and (max-width: 768px) {
    .block-container { padding: 1rem 0.7rem 6rem; }
    .hero { padding: 5px 5px 15px; }
    [data-testid="stChatMessage"] { padding: 10px; border-radius: 12px; margin-bottom: 10px; }
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li { font-size: 14px; line-height: 1.6; }
    .welcome { padding: 22px 12px; }
    .welcome .emoji { font-size: 38px; }
    .welcome p { font-size: 14px; line-height: 1.6; }
}

/* ---------- Small mobile ---------- */
@media screen and (max-width: 400px) {
    .block-container { padding-left: 8px; padding-right: 8px; }
    [data-testid="stChatMessage"] { padding: 8px; }
}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


# ==========================================
# 3. SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


# ==========================================
# 4. GEMINI AI MODEL
# ==========================================

DEFAULT_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash"]
SKIP_WORDS = ("tts", "image", "embedding", "live", "audio", "robotics", "computer-use", "aqa")


@st.cache_data(ttl=3600, show_spinner=False)
def list_gemini_models(api_key: str) -> list:
    """Google se wo models mangta hai jo aapki key ke liye available hain."""
    if not api_key:
        return DEFAULT_MODELS
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        names = []
        for m in client.models.list():
            name = (m.name or "").replace("models/", "")
            actions = getattr(m, "supported_actions", None) or []
            if (
                name.startswith("gemini")
                and "generateContent" in actions
                and not any(w in name for w in SKIP_WORDS)
            ):
                names.append(name)
        if not names:
            return DEFAULT_MODELS
        # flash models pehle, phir baaki
        names = sorted(set(names), key=lambda n: ("flash" not in n, n), reverse=False)
        preferred = [n for n in DEFAULT_MODELS if n in names]
        return preferred + [n for n in names if n not in preferred]
    except Exception:
        return DEFAULT_MODELS


@st.cache_resource
def get_model(model_name: str):
    api_key = find_api_key()

    if not api_key:
        found = LOADED_ENV if LOADED_ENV else "koi .env file nahi mili"
        names = ", ".join(f"`{n}`" for n in ENV_VARS) or "koi variable nahi mila"
        raise ValueError(
            f"Gemini API key nahi mili.\n\n"
            f"- .env file: {found}\n"
            f"- Us file ke variable names: {names}\n\n"
            f"File me ye line honi chahiye: `GOOGLE_API_KEY=your_key_here`"
        )

    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        # Gemini 3+ ke liye 1.0 recommended hai
        temperature=1.0 if model_name.startswith("gemini-3") else 0.7,
        max_retries=2,
    )


def extract_text(content) -> str:
    """Gemini kabhi string, kabhi content-blocks ki list deta hai; dono ko text me badlo."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type", "text") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


# ==========================================
# 5. SIDEBAR
# ==========================================

with st.sidebar:
    st.title("🤖 My AI Assistant")
    st.caption("Your personal intelligent chatbot")
    st.divider()

    st.subheader("💬 Chat Options")
    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

    st.divider()

    st.subheader("✨ My Capabilities")
    st.write("🐍 Python Programming")
    st.write("🧠 Artificial Intelligence")
    st.write("📊 Data Science")
    st.write("💻 Web Development")
    st.write("📚 Learning & Education")
    st.write("🌍 General Knowledge")

    st.divider()

    st.subheader("🧠 Model")
    _models = list_gemini_models(find_api_key())
    MODEL_NAME = st.selectbox(
        "Gemini model",
        _models,
        index=0,
        label_visibility="collapsed",
    )
    _custom = st.text_input(
        "Ya apna model naam likhein (optional)",
        placeholder="e.g. gemini-3.8-flash",
    ).strip()
    if _custom:
        MODEL_NAME = _custom.replace("models/", "")

    st.divider()

    st.subheader("🔑 API Status")
    if find_api_key():
        st.success("API key loaded")
        st.caption(f".env: {LOADED_ENV}")
    else:
        st.error("API key not found")
        if LOADED_ENV:
            st.caption(f"File mili: {LOADED_ENV}")
            st.caption("Variables: " + (", ".join(ENV_VARS) or "koi nahi"))
        else:
            st.caption("`.env` file nahi mili")

    st.divider()
    st.caption("Powered by LangChain + Google Gemini")


# ==========================================
# 6. HEADER
# NOTE: HTML me indentation / blank lines NAHI honi chahiye,
# warna Markdown usse code block bana deta hai.
# ==========================================

HEADER_HTML = (
    '<div class="hero">'
    '<h1>🤖 My AI Chatbot</h1>'
    '<p>Your intelligent AI assistant. Ask anything and get instant answers.</p>'
    '<div class="online">● AI SYSTEM ONLINE</div>'
    '</div>'
)

st.markdown(HEADER_HTML, unsafe_allow_html=True)


# ==========================================
# 7. INPUT (pehle read karte hain taaki welcome screen sahi hide ho)
# ==========================================

typed_prompt = st.chat_input("✍️ Type your message here...")

prompt = typed_prompt or st.session_state.pending_prompt
st.session_state.pending_prompt = None


# ==========================================
# 8. WELCOME SCREEN
# ==========================================

if not st.session_state.messages and not prompt:

    WELCOME_HTML = (
        '<div class="welcome">'
        '<div class="emoji">👋 🤖</div>'
        '<h2>Hello! Welcome to My AI Chatbot</h2>'
        '<p>I am your personal AI assistant. Ask me anything about Python, '
        'Artificial Intelligence, Machine Learning, Data Science or general knowledge.</p>'
        '</div>'
    )

    st.markdown(WELCOME_HTML, unsafe_allow_html=True)
    st.markdown("### 💡 Try asking")

    suggestions = [
        "🐍 Explain Python programming",
        "🧠 What is Artificial Intelligence?",
        "📊 Explain Machine Learning",
        "💻 How does Django work?",
    ]

    col1, col2 = st.columns(2)   # mobile par automatically stack ho jaate hain

    for i, text in enumerate(suggestions):
        with (col1 if i % 2 == 0 else col2):
            if st.button(text, key=f"sug_{i}", use_container_width=True):
                # emoji hata kar clean prompt bhejo
                st.session_state.pending_prompt = text.split(" ", 1)[1]
                st.rerun()


# ==========================================
# 9. DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ==========================================
# 10a. RETRY + FALLBACK (503 / 429 / overload ke liye)
# ==========================================

TEMP_ERRORS = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded", "high demand", "500", "INTERNAL", "timed out", "timeout")
RETRIES_PER_MODEL = 2      # har model par kitni baar dobara try
RETRY_WAIT = 3             # seconds (har retry par badhta hai)
MAX_FALLBACK_MODELS = 3    # kitne doosre models try karne hain


def is_temporary(err: Exception) -> bool:
    text = str(err)
    return any(t.lower() in text.lower() for t in TEMP_ERRORS)


def ask_with_fallback(messages, primary: str, status):
    """Pehle chune hue model se try karta hai; 503 aaye to retry, phir doosre models."""
    candidates = [primary] + [m for m in _models if m != primary][:MAX_FALLBACK_MODELS]
    last_error = None

    for model_name in candidates:
        for attempt in range(RETRIES_PER_MODEL + 1):
            try:
                status.update(label=f"🤖 {model_name} se jawab la raha hoon...")
                response = get_model(model_name).invoke(messages)
                return extract_text(response.content), model_name
            except Exception as err:
                last_error = err
                if not is_temporary(err):
                    raise                      # asli error (key galat, model nahi mila...)
                if attempt < RETRIES_PER_MODEL:
                    wait = RETRY_WAIT * (attempt + 1)
                    status.update(label=f"⏳ {model_name} busy hai, {wait}s baad retry...")
                    time.sleep(wait)
        status.update(label=f"↪️ {model_name} busy hai, doosra model try kar raha hoon...")

    raise last_error


# ==========================================
# 10. AI RESPONSE
# ==========================================

SYSTEM_PROMPT = """You are a helpful, intelligent and friendly AI assistant.

Your responsibilities:
1. Answer questions accurately.
2. Explain concepts in simple English.
3. Help with Python programming.
4. Help with AI and Machine Learning.
5. Help with Data Science.
6. Provide complete code when requested.
7. Explain code step by step.
8. Remember previous conversation context.
9. Use headings and bullet points when useful.
10. Give clear and useful answers.

Be professional, friendly and conversational."""

if prompt:

    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            with st.status("🤖 AI is thinking...", expanded=False) as status:
                messages = [SystemMessage(content=SYSTEM_PROMPT)]

                # Pichli 20 messages ka context (current prompt ko chhodkar)
                for item in st.session_state.messages[:-1][-20:]:
                    if item["role"] == "user":
                        messages.append(HumanMessage(content=item["content"]))
                    else:
                        messages.append(AIMessage(content=item["content"]))

                messages.append(HumanMessage(content=prompt))

                answer, used_model = ask_with_fallback(messages, MODEL_NAME, status)

                if not answer.strip():
                    answer = "⚠️ Model ne khaali jawab diya. Dobara try karein."

                status.update(label=f"✅ Done ({used_model})", state="complete")

            st.markdown(answer)

            if used_model != MODEL_NAME:
                st.caption(f"ℹ️ {MODEL_NAME} busy tha, isliye `{used_model}` se jawab diya gaya.")

            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )

        except Exception as e:
            if is_temporary(e):
                st.error(
                    "Google ke servers par abhi bahut load hai (kai models try kiye). "
                    "Thodi der baad dobara message bhej dein."
                )
                st.caption(f"Detail: {str(e)[:300]}")
            else:
                st.error(f"AI Error: {str(e)}")
            # failed user message hata do
            st.session_state.messages.pop()
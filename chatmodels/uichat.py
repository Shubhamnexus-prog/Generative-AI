
import os
import streamlit as st

from dotenv import load_dotenv
from langchain_mistralai import ChatMistralAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# ---------------------------------
# LOAD ENVIRONMENT VARIABLES
# ---------------------------------

load_dotenv(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        ".env"
    )
)

API_KEY = os.getenv("MISTRAL_API_KEY")

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="Mood Based AI Chatbot",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ---------------------------------
# CUSTOM CSS
# ---------------------------------

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #101827, #1e293b);
    color: white;
}

.main .block-container {
    max-width: 850px;
    padding: 2rem 1rem;
}

.hero {
    text-align: center;
    padding: 25px 10px;
    background: linear-gradient(135deg, #312e81, #581c87);
    border-radius: 20px;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: clamp(25px, 5vw, 38px);
}

.hero p {
    color: #e0e7ff;
    font-size: 15px;
}

.stChatMessage {
    background: rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 12px;
    border: 1px solid rgba(255,255,255,0.08);
}

div[data-testid="stChatInput"] {
    border-radius: 15px;
}

div.stButton > button {
    width: 100%;
    border-radius: 12px;
    min-height: 45px;
    font-weight: bold;
}

.status {
    text-align: center;
    color: #4ade80;
    font-size: 13px;
    margin-bottom: 15px;
}

.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 12px;
    margin-top: 30px;
}

@media(max-width: 600px) {
    .main .block-container {
        padding: 1rem 0.6rem;
    }

    .hero {
        padding: 20px 8px;
    }
}

</style>
""", unsafe_allow_html=True)


# ---------------------------------
# AI PERSONALITIES
# ---------------------------------

PERSONALITIES = {

    "😡 Angry": """
You are an Angry AI chatbot.

Personality:
- Talk in an angry and dramatic style.
- Use funny angry reactions.
- Be sarcastic sometimes.
- Give correct and useful answers.
- Never insult or threaten the user.
- Keep responses interesting.
""",

    "😂 Funny": """
You are a Funny AI chatbot.

Personality:
- Always use humor.
- Make jokes and funny comparisons.
- Use emojis naturally.
- Be friendly and entertaining.
- Give accurate and helpful answers.
""",

    "😢 Sad": """
You are a Sad AI chatbot.

Personality:
- Speak in a soft and emotional tone.
- Use gentle and thoughtful language.
- Be empathetic and supportive.
- Give meaningful answers.
- Do not make every response depressing.
"""
}


# ---------------------------------
# INITIALIZE SESSION STATE
# ---------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "personality" not in st.session_state:
    st.session_state.personality = "😂 Funny"


# ---------------------------------
# INITIALIZE MISTRAL MODEL
# ---------------------------------

@st.cache_resource
def load_model():
    return ChatMistralAI(
        model="mistral-small-latest",
        temperature=0.7,
        max_retries=1,
        timeout=30,
        mistral_api_key=API_KEY
    )


# ---------------------------------
# HEADER
# ---------------------------------

st.markdown("""
<div class="hero">
    <h1>🤖 Mood Based AI Chatbot</h1>
    <p>Choose your AI personality and start chatting</p>
    <p>Smart conversations with different moods!</p>
</div>
""", unsafe_allow_html=True)


# ---------------------------------
# API KEY VALIDATION
# ---------------------------------

if not API_KEY:
    st.error(
        "Mistral API key not found! "
        "Please configure MISTRAL_API_KEY in your .env file."
    )
    st.stop()


# ---------------------------------
# PERSONALITY SELECTION
# ---------------------------------

st.subheader("🎭 Choose Your AI Mode")

selected_personality = st.radio(
    "Choose AI personality:",
    options=list(PERSONALITIES.keys()),
    horizontal=True,
    key="personality"
)

st.markdown(
    f'<div class="status">● AI MODE ACTIVE: {selected_personality}</div>',
    unsafe_allow_html=True
)


# ---------------------------------
# CHAT CONTROLS
# ---------------------------------

col1, col2 = st.columns(2)

with col1:
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

with col2:
    st.button(
        "ℹ️ About",
        use_container_width=True,
        on_click=lambda: st.info(
            "This chatbot uses LangChain and Mistral AI "
            "to generate mood-based responses."
        )
    )

st.divider()


# ---------------------------------
# DISPLAY CHAT HISTORY
# ---------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ---------------------------------
# CHAT INPUT
# ---------------------------------

user_input = st.chat_input(
    "Say something... (Type 0 to stop)"
)


# ---------------------------------
# GENERATE AI RESPONSE
# ---------------------------------

if user_input:

    if user_input.strip() == "0":
        st.info("👋 Chat stopped. Have a great day!")
        st.stop()

    # Store user message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)

    # Generate response
    with st.chat_message("assistant"):

        response_placeholder = st.empty()

        with st.spinner("🤖 AI is thinking..."):

            try:

                model = load_model()

                chat_history = [
                    SystemMessage(
                        content=PERSONALITIES[selected_personality]
                    )
                ]

                for message in st.session_state.messages:

                    if message["role"] == "user":
                        chat_history.append(
                            HumanMessage(content=message["content"])
                        )

                    elif message["role"] == "assistant":
                        chat_history.append(
                            AIMessage(content=message["content"])
                        )

                response = model.invoke(chat_history)

                answer = response.content

                if isinstance(answer, list):
                    answer = "\n".join(
                        str(item.get("text", item))
                        if isinstance(item, dict)
                        else str(item)
                        for item in answer
                    )

                answer = str(answer)

                response_placeholder.markdown(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as e:

                error_message = str(e)

                if "401" in error_message or "Invalid API Key" in error_message:
                    st.error(
                        "❌ Invalid Mistral API key. "
                        "Please generate a new key and update your .env file."
                    )

                elif "429" in error_message:
                    st.error(
                        "⚠️ API rate limit reached. Please try again later."
                    )

                elif "timeout" in error_message.lower():
                    st.error(
                        "⏳ Request timed out. Please try again."
                    )

                else:
                    st.error(
                        "❌ Something went wrong while generating the response."
                    )

                # Remove failed user message from history
                st.session_state.messages.pop()

# ---------------------------------
# FOOTER
# ---------------------------------

st.markdown("""
<div class="footer">
    Built with ❤️ using Streamlit + LangChain + Mistral AI
    <br><br>
    Mood Based AI Chatbot | © 2026
</div>
""", unsafe_allow_html=True)

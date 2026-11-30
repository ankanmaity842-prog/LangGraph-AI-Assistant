
import streamlit as st
import uuid

from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage


st.set_page_config(
    page_title="Your AI Assistant",
    page_icon="🧠",
    layout="wide"
)


# Session state
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = str(uuid.uuid4())

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True


# Sidebar
with st.sidebar:
    st.title("✨ AI Assistant")
    st.caption("Your personal AI companion")

    st.toggle("Dark mode", key="dark_mode")

    st.divider()

    if st.button("＋ New Chat", use_container_width=True):
        st.session_state["message_history"] = []
        st.session_state["thread_id"] = str(uuid.uuid4())
        st.rerun()

    st.divider()

    st.markdown("### About")
    st.caption("Powered by LangGraph and Google Gemini")

    st.markdown("### Features")
    st.caption("• AI conversations")
    st.caption("• Context-aware responses")
    st.caption("• Intelligent assistance")


# Theme colors
if st.session_state["dark_mode"]:
    background = "#0d111b"
    sidebar_background = "#141b2b"

    user_background = "#f4f4f5"
    assistant_background = "#18181b"

    user_text = "#18181b"
    assistant_text = "#ffffff"

    text_color = "#e8edf7"
    muted_color = "#9aa9c4"
    border_color = "#2b3850"

    button_background = "#1c273a"
    hover_background = "#293750"

    accent_color = "#8b9cff"
    input_background = "#151e2e"
    input_text_color = "#f1f5ff"
    input_placeholder = "#8493ad"
    heading_color = "#f1f5ff"

else:
    background = "#edf2fa"
    sidebar_background = "#e2eaf6"

    user_background = "#18181b"
    assistant_background = "#526DE5"

    user_text = "#ffffff"
    assistant_text = "#ffffff"

    text_color = "#26344d"
    muted_color = "#64748b"
    border_color = "#cbd7e8"

    button_background = "#f4f7fc"
    hover_background = "#e4ecf9"

    accent_color = "#526DE5"
    input_background = "#f8faff"
    input_text_color = "#26344d"
    input_placeholder = "#71819b"
    heading_color = "#243450"


# Custom styling
st.markdown(f"""
<style>

/* Main application */
.stApp {{
    background: {background} !important;
    color: {text_color} !important;
}}

[data-testid="stAppViewContainer"],
[data-testid="stMain"] {{
    background: {background} !important;
}}

.block-container {{
    max-width: 950px;
    padding-top: 2rem;
    padding-bottom: 7rem;
}}

/* Top toolbar */
[data-testid="stHeader"] {{
    background: {background} !important;
}}

[data-testid="stToolbar"] {{
    background: transparent !important;
}}

[data-testid="stHeader"] button {{
    color: {text_color} !important;
}}

/* Sidebar */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div {{
    background: {sidebar_background} !important;
}}

[data-testid="stSidebar"] * {{
    color: {text_color};
}}

/* Chat message cards */
[data-testid="stChatMessage"] {{
    border: 1px solid {border_color} !important;
    border-radius: 18px !important;
    padding: 18px 20px !important;
    margin-bottom: 16px !important;
    box-shadow: 0 4px 14px rgba(40, 60, 100, 0.05);
}}

/* User message bubble */
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-user"]
) {{
    background: {user_background} !important;
    border-color: {border_color} !important;
}}

[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-user"]
) p,
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-user"]
) li,
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-user"]
) span {{
    color: {user_text} !important;
}}

/* Bot message bubble */
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-assistant"]
) {{
    background: {assistant_background} !important;
    border-color: {border_color} !important;
}}

[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-assistant"]
) p,
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-assistant"]
) li,
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-assistant"]
) span {{
    color: {assistant_text} !important;
}}

/* Message spacing */
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li {{
    line-height: 1.75;
    font-size: 15px;
}}

/* Bottom chat area */
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottom"] > div > div {{
    background: {background} !important;
}}

[data-testid="stBottom"] {{
    border-top: 1px solid {border_color} !important;
    box-shadow: none !important;
}}

/* Chat input */
[data-testid="stChatInput"] {{
    background: {input_background} !important;
    border: 1.5px solid {border_color} !important;
    border-radius: 18px !important;
    box-shadow: 0 4px 18px rgba(40, 60, 100, 0.08) !important;
    overflow: hidden !important;
}}

[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] > div > div {{
    background: {input_background} !important;
    border-radius: 18px !important;
}}

/* Typing area */
[data-testid="stChatInput"] textarea,
[data-testid="stChatInput"] textarea:focus {{
    background: transparent !important;
    color: {input_text_color} !important;
    -webkit-text-fill-color: {input_text_color} !important;
    caret-color: {accent_color} !important;
    font-size: 16px !important;
}}

[data-testid="stChatInput"] textarea::placeholder {{
    color: {input_placeholder} !important;
    -webkit-text-fill-color: {input_placeholder} !important;
    opacity: 1 !important;
}}

/* Send button */
[data-testid="stChatInput"] button {{
    background: {accent_color} !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
}}

[data-testid="stChatInput"] button:hover {{
    filter: brightness(1.08);
}}

/* General buttons */
.stButton > button {{
    background: {button_background} !important;
    color: {text_color} !important;
    border: 1px solid {border_color} !important;
    border-radius: 12px !important;
    padding: 10px 15px;
    transition: all 0.2s ease;
}}

.stButton > button:hover {{
    background: {hover_background} !important;
    border-color: {accent_color} !important;
    color: {accent_color} !important;
    transform: translateY(-1px);
}}

/* Headings */
h1, h2, h3 {{
    color: {heading_color} !important;
}}

p, label {{
    color: {text_color};
}}

/* Welcome screen */
.welcome-title {{
    text-align: center;
    font-size: 42px;
    font-weight: 750;
    color: {heading_color};
    letter-spacing: -1.5px;
    margin-top: 100px;
    margin-bottom: 15px;
}}

.welcome-subtitle {{
    text-align: center;
    font-size: 17px;
    color: {muted_color};
    margin-bottom: 40px;
}}

/* Dividers */
hr {{
    border-color: {border_color} !important;
}}

/* Scrollbar */
::-webkit-scrollbar {{
    width: 8px;
}}

::-webkit-scrollbar-thumb {{
    background: {border_color};
    border-radius: 10px;
}}

</style>
""", unsafe_allow_html=True)


# LangGraph configuration
CONFIG = {
    "configurable": {
        "thread_id": st.session_state["thread_id"]
    }
}


# Welcome screen
if not st.session_state["message_history"]:
    st.markdown(
        '<div class="welcome-title">'
        'How can I help you today?'
        '</div>'
        '<div class="welcome-subtitle">'
        'Ask me anything. Let\'s explore together.'
        '</div>',
        unsafe_allow_html=True
    )


# Display conversation history
for message in st.session_state["message_history"]:

    if message["role"] == "user":
        avatar = "👤"
    else:
        avatar = "🐼"

    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])


# Chat input
user_input = st.chat_input("Message your AI assistant...")

if user_input:

    st.session_state["message_history"].append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)

    # Generate assistant response
    with st.chat_message("assistant", avatar="🐼"):

        with st.spinner("Thinking..."):
            response = chatbot.invoke(
                {
                    "messages": [
                        HumanMessage(content=user_input)
                    ]
                },
                config=CONFIG
            )

            content = response["messages"][-1].content

            if isinstance(content, list):
                ai_message = "".join(
                    block.get("text", "")
                    for block in content
                    if isinstance(block, dict)
                    and block.get("type") == "text"
                )
            else:
                ai_message = str(content)

        st.markdown(ai_message)

    st.session_state["message_history"].append({
        "role": "assistant",
        "content": ai_message
    })










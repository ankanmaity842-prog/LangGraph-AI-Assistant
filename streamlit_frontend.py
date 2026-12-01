import streamlit as st
import uuid
import markdown
import bleach
from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage

st.set_page_config(
    page_title="Your AI Assistant",
    page_icon="✨",
    layout="wide"
)

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = str(uuid.uuid4())

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True

with st.sidebar:

    st.title("✨ AI Assistant")
    st.caption("Your personal AI companion")

    st.toggle(
        "Dark mode",
        key="dark_mode"
    )

    st.divider()

    if st.button(
        "＋ New Chat",
        use_container_width=True
    ):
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

    background = "#0B0F19"
    sidebar_background = "#111827"

    user_background = "#27272A"
    user_text = "#FFFFFF"

    assistant_background = "#0B101C"
    assistant_text = "#FFFFFF"

    text_color = "#F1F5F9"
    muted_color = "#94A3B8"
    border_color = "#293548"

    button_background = "#172033"
    hover_background = "#26344B"

    accent_color = "#077482"

    input_background = "#111827"
    input_text_color = "#F8FAFC"
    input_placeholder = "#94A3B8"

    heading_color = "#F8FAFC"

else:

    background = "#EDF2FA"
    sidebar_background = "#E2EAF6"

    user_background = "#D8D8F8"
    user_text = "#030303"

    assistant_background = "#DCE8F5"
    assistant_text = "#111827"

    text_color = "#26344D"
    muted_color = "#64748B"
    border_color = "#CBD7E8"

    button_background = "#F4F7FC"
    hover_background = "#E4ECF9"

    accent_color = "#0F766E"

    input_background = "#F8FAFF"
    input_text_color = "#26344D"
    input_placeholder = "#71819B"

    heading_color = "#243450"


st.markdown(
    f"""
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


/* Header */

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


/* Chat layout*/

.chat-container {{
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 18px;
    margin-top: 16px;
    margin-bottom: 16px;
}}

.chat-row {{
    display: flex;
    width: 100%;
    box-sizing: border-box;
}}

/* User goes to the right */
.chat-row.user {{
    justify-content: flex-end;
}}

/* Assistant stays on the left */
.chat-row.assistant {{
    justify-content: flex-start;
}}


/* Chat bubbles */

.chat-bubble {{
    box-sizing: border-box;

    padding: 14px 18px;

    border-radius: 18px;

    font-size: 15px;
    line-height: 1.75;

    overflow-wrap: anywhere;
    word-break: normal;

    min-width: 0;
}}


/* User bubble */

.chat-row.user .chat-bubble {{
    background: {user_background};
    color: {user_text};

    border: 1px solid #3F3F46;

    width: fit-content;
    max-width: 75%;

    border-bottom-right-radius: 5px;
}}


/* Assistant bubble */

.chat-row.assistant .chat-bubble {{
    background: {assistant_background};
    color: {assistant_text};

    border: 1px solid {border_color};

    width: fit-content%;
    max-width: 85%;

    border-bottom-left-radius: 5px;
}}


/*  Message text */

.chat-bubble,
.chat-bubble * {{
    color: inherit !important;
}}

.chat-bubble p {{
    margin-top: 0;
    margin-bottom: 0.8em;
}}

.chat-bubble p:last-child {{
    margin-bottom: 0;
}}

.chat-bubble h1,
.chat-bubble h2,
.chat-bubble h3,
.chat-bubble h4 {{
    color: inherit !important;

    font-weight: 700;
    line-height: 1.4;

    margin-top: 1em;
    margin-bottom: 0.6em;
}}

.chat-bubble h1 {{
    font-size: 1.6em;
}}

.chat-bubble h2 {{
    font-size: 1.4em;
}}

.chat-bubble h3 {{
    font-size: 1.2em;
}}

.chat-bubble ul,
.chat-bubble ol {{
    padding-left: 1.5rem;
    margin-top: 0.5em;
    margin-bottom: 0.8em;
}}

.chat-bubble li {{
    margin-bottom: 5px;
}}

.chat-bubble blockquote {{
    border-left: 4px solid {accent_color};
    padding-left: 14px;
    margin-left: 0;
    opacity: 0.9;
}}


/* Code blocks */

.chat-bubble pre {{
    background: rgba(0, 0, 0, 0.28);

    padding: 14px;
    border-radius: 12px;

    overflow-x: auto;
    max-width: 100%;
}}

.chat-bubble pre code {{
    color: #E2E8F0 !important;
    background: transparent !important;

    padding: 0;
}}

.chat-bubble code {{
    background: rgba(0, 0, 0, 0.15);

    padding: 2px 5px;
    border-radius: 5px;

    font-size: 0.9em;
}}


/* Tables */

.chat-bubble table {{
    width: 100%;
    border-collapse: collapse;
    display: block;
    overflow-x: auto;
}}

.chat-bubble th,
.chat-bubble td {{
    border: 1px solid {border_color};

    padding: 8px 12px;
    text-align: left;
}}

.chat-bubble th {{
    font-weight: 700;
}}


/* Links */

.chat-bubble a {{
    color: {accent_color} !important;
    text-decoration: underline;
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


/*  Bottom chat input */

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

    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.08) !important;

    overflow: hidden !important;
}}

[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] > div > div {{
    background: {input_background} !important;
    border-radius: 18px !important;
}}


/* Input text */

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


/*  General buttons */

.stButton > button {{
    background: {button_background} !important;
    color: {text_color} !important;

    border: 1px solid {border_color} !important;
    border-radius: 12px !important;

    padding: 10px 15px !important;

    transition: all 0.2s ease;
}}

.stButton > button:hover {{
    background: {hover_background} !important;

    border-color: {accent_color} !important;
    color: {accent_color} !important;

    transform: translateY(-1px);
}}


/* General text */

h1, h2, h3 {{
    color: {heading_color} !important;
}}

p, label {{
    color: {text_color};
}}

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


/* Responsive */

@media (max-width: 768px) {{

    .chat-row.user .chat-bubble {{
        max-width: 90%;
    }}

    .block-container {{
        padding-left: 1rem;
        padding-right: 1rem;
    }}

    .welcome-title {{
        font-size: 32px;
        margin-top: 60px;
    }}
}}

</style>
""",
    unsafe_allow_html=True
)


def render_message(role, content):

    role_class = (
        "user"
        if role == "user"
        else "assistant"
    )

    # Convert Markdown to HTML
    html_content = markdown.markdown(
        str(content),
        extensions=[
            "fenced_code",
            "tables",
            "nl2br",
        ]
    )
    allowed_tags = [
        "p", "br",
        "strong", "b",
        "em", "i",
        "del", "s",
        "h1", "h2", "h3", "h4",
        "ul", "ol", "li",
        "blockquote",
        "pre", "code",
        "table", "thead", "tbody",
        "tr", "th", "td",
        "a",
    ]

    allowed_attributes = {
        "a": ["href", "title"],
        "code": ["class"],
        "th": ["align"],
        "td": ["align"],
    }

    safe_html = bleach.clean(
        html_content,
        tags=allowed_tags,
        attributes=allowed_attributes,
        protocols=["http", "https", "mailto"],
        strip=True,
    )

    st.markdown(
        f"""
        <div class="chat-container">
            <div class="chat-row {role_class}">
                <div class="chat-bubble">
                    {safe_html}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

CONFIG = {
    "configurable": {
        "thread_id": st.session_state["thread_id"]
    }
}


if not st.session_state["message_history"]:

    st.markdown(
        f"""
        <div class="welcome-title">
            How can I help you today?
        </div>

        <div class="welcome-subtitle">
            Ask me anything. Let's explore together.
        </div>
        """,
        unsafe_allow_html=True
    )


for message in st.session_state["message_history"]:

    render_message(
        message["role"],
        message["content"]
    )

# Chat input

user_input = st.chat_input(
    "Message your AI assistant..."
)

if user_input:

    st.session_state["message_history"].append({"role": "user","content": user_input })

    render_message(
        "user",
        user_input
    )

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

        # Handle Gemini response
        if isinstance(content, list):

            ai_message = "".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict)
                and block.get("type") == "text"
            )

        else:
            ai_message = str(content)

    
    render_message(
        "assistant",
        ai_message
    )

    st.session_state["message_history"].append({
        "role": "assistant",
        "content": ai_message
    })











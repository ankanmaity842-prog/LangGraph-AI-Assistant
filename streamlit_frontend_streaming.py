import re
import time
import uuid
import markdown
import bleach
import streamlit as st
from langgraph_backend import chatbot, extract_text
from langchain_core.messages import HumanMessage, AIMessageChunk

st.set_page_config(page_title="LangAI Assistant", page_icon="✨", layout="wide")

STREAM_DELAY = 0.05  # seconds per word; raise for slower, lower for faster


DEFAULTS = {
    "message_history": [],
    "thread_id": lambda: str(uuid.uuid4()),
    "dark_mode": True,
    "pending_prompt": None,
    "threads": lambda: [],
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value() if callable(value) else value



def reset_chat():
    st.session_state["message_history"] = []
    st.session_state["thread_id"] = str(uuid.uuid4())
    st.session_state["pending_prompt"] = None


def load_thread(thread_id):
    st.session_state["thread_id"] = thread_id
    st.session_state["pending_prompt"] = None

    state = chatbot.get_state({"configurable": {"thread_id": thread_id}})
    messages = (state.values or {}).get("messages", []) if state else []

    loaded = []
    for m in messages:
        if m.type not in ("human", "ai"):
            continue
        text = extract_text(m.content).strip()
        if not text:
            continue
        entry = {"role": "user" if m.type == "human" else "assistant", "content": text}
        if m.additional_kwargs.get("error"):
            entry["error"] = True
        loaded.append(entry)

    st.session_state["message_history"] = loaded


def history_as_markdown():
    lines = ["# LangAI conversation", ""]
    for m in st.session_state["message_history"]:
        who = "You" if m["role"] == "user" else "LangAI"
        lines += [f"**{who}**", "", str(m["content"]), ""]
    return "\n".join(lines)



with st.sidebar:
    st.markdown(
        """
<div class="brand">
<div class="brand-logo">✨</div>
<div>
<div class="brand-name">LangAI</div>
<div class="brand-tag">Your AI companion</div>
</div>
</div>
""",
        unsafe_allow_html=True,
    )

    if st.button("＋  New chat", use_container_width=True, key="new_chat"):
        reset_chat()
        st.toast("Started a new chat", icon="✨")
        st.rerun()

    st.toggle("🌙  Dark mode", key="dark_mode")

    history = st.session_state["message_history"]
    current_id = st.session_state["thread_id"]

    st.markdown('<div class="side-title conv-title">My Conversations</div>', unsafe_allow_html=True)

    if not st.session_state["threads"]:
        st.caption("No conversations yet")

    for tid in st.session_state["threads"]:
        active = tid == current_id
        key = f"thread_active_{tid}" if active else f"thread_{tid}"
        if st.button(tid, key=key, use_container_width=True):
            if not active:
                load_thread(tid)
                st.rerun()

    if history:
        st.download_button(
            "⬇  Save chat as Markdown",
            data=history_as_markdown(),
            file_name="langai-chat.md",
            mime="text/markdown",
            use_container_width=True,
            key="download_chat",
        )

    st.markdown(
        '<div class="side-foot">Powered by LangGraph and Google Gemini</div>',
        unsafe_allow_html=True,
    )


if st.session_state["dark_mode"]:
    theme = """
    --bg: #0A0E1A;
    --bg-glow-1: rgba(124, 58, 237, 0.20);
    --bg-glow-2: rgba(6, 182, 212, 0.14);
    --sidebar: #0E1424;
    --surface: rgba(255, 255, 255, 0.045);
    --surface-strong: rgba(255, 255, 255, 0.08);
    --border: rgba(255, 255, 255, 0.10);
    --text: #E8ECF6;
    --muted: #8B95AD;
    --heading: #FFFFFF;
    --accent: #8B5CF6;
    --accent-2: #06B6D4;
    --user-grad: linear-gradient(135deg, #7C3AED 0%, #4F46E5 55%, #0891B2 100%);
    --user-text: #FFFFFF;
    --code-bg: rgba(0, 0, 0, 0.40);
    --link: #67E8F9;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
    --input-bg: #121A2E;
    --danger: #F87171;
    --danger-bg: rgba(248, 113, 113, 0.10);
    """
else:
    theme = """
    --bg: #F4F6FC;
    --bg-glow-1: rgba(139, 92, 246, 0.14);
    --bg-glow-2: rgba(6, 182, 212, 0.12);
    --sidebar: #FFFFFF;
    --surface: rgba(255, 255, 255, 0.85);
    --surface-strong: #FFFFFF;
    --border: rgba(30, 41, 90, 0.10);
    --text: #1E2A44;
    --muted: #6B7794;
    --heading: #111A33;
    --accent: #7C3AED;
    --accent-2: #0891B2;
    --user-grad: linear-gradient(135deg, #7C3AED 0%, #6366F1 55%, #0EA5E9 100%);
    --user-text: #FFFFFF;
    --code-bg: rgba(15, 23, 42, 0.07);
    --link: #6D28D9;
    --shadow: 0 10px 30px rgba(30, 41, 90, 0.10);
    --input-bg: #FFFFFF;
    --danger: #B91C1C;
    --danger-bg: rgba(185, 28, 28, 0.07);
    """

STATIC_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, .stApp, [class*="css"] {
    font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
    background:
        radial-gradient(900px 500px at 15% -5%, var(--bg-glow-1), transparent 60%),
        radial-gradient(800px 500px at 100% 0%, var(--bg-glow-2), transparent 60%),
        var(--bg) !important;
    color: var(--text) !important;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"] { background: transparent !important; }
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stHeader"] button { color: var(--text) !important; }
[data-testid="stToolbar"] { background: transparent !important; }

.block-container { max-width: 920px; padding-top: 1.5rem; padding-bottom: 8rem; }

[data-testid="stSidebar"],
[data-testid="stSidebar"] > div {
    background: var(--sidebar) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text); }

.brand { display: flex; align-items: center; gap: 12px; margin: 4px 0 18px 0; }
.brand-logo {
    width: 44px; height: 44px; border-radius: 14px;
    display: flex; align-items: center; justify-content: center; font-size: 22px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    box-shadow: 0 6px 18px rgba(124, 58, 237, 0.45);
}
.brand-name { font-size: 20px; font-weight: 800; letter-spacing: -0.5px; color: var(--heading); }
.brand-tag { font-size: 12px; color: var(--muted) !important; }

.side-card {
    margin: 14px 0; padding: 14px 16px; border-radius: 16px;
    background: var(--surface); border: 1px solid var(--border);
}
.side-title {
    font-size: 12px; font-weight: 700; letter-spacing: 0.4px;
    color: var(--muted) !important; margin-bottom: 6px;
}
.side-item { font-size: 13.5px; padding: 2px 0; }
.side-foot { margin-top: 16px; font-size: 11.5px; color: var(--muted) !important; text-align: center; }

.chat-row { display: flex; align-items: flex-start; gap: 12px; width: 100%; margin: 14px 0; }
.chat-row.new { animation: rise 0.3s ease both; }
.chat-row.user { flex-direction: row-reverse; }

@keyframes rise {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}

.avatar {
    flex: 0 0 38px; width: 38px; height: 38px; border-radius: 12px;
    display: flex; align-items: center; justify-content: center; font-size: 18px;
}
.avatar.assistant {
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    box-shadow: 0 4px 14px rgba(124, 58, 237, 0.40);
}
.avatar.user { background: var(--surface-strong); border: 1px solid var(--border); }

.chat-bubble {
    box-sizing: border-box; min-width: 0; padding: 14px 18px; border-radius: 20px;
    font-size: 15px; line-height: 1.75; overflow-wrap: anywhere; box-shadow: var(--shadow);
}
.chat-row.user .chat-bubble {
    background: var(--user-grad); color: var(--user-text);
    max-width: 75%; border-top-right-radius: 6px;
}
.chat-row.assistant .chat-bubble {
    background: var(--surface); color: var(--text); border: 1px solid var(--border);
    backdrop-filter: blur(12px); max-width: 88%; border-top-left-radius: 6px;
}
.chat-row.assistant.error .chat-bubble {
    background: var(--danger-bg); border-color: var(--danger); color: var(--text);
}

.chat-bubble p { margin: 0 0 0.8em 0; }
.chat-bubble p:last-child { margin-bottom: 0; }

.chat-bubble h1, .chat-bubble h2, .chat-bubble h3, .chat-bubble h4 {
    color: var(--heading); font-weight: 700; line-height: 1.35; margin: 1em 0 0.5em 0;
}
.chat-row.user .chat-bubble h1, .chat-row.user .chat-bubble h2,
.chat-row.user .chat-bubble h3, .chat-row.user .chat-bubble h4 { color: var(--user-text); }
.chat-bubble h1 { font-size: 1.5em; }
.chat-bubble h2 { font-size: 1.3em; }
.chat-bubble h3 { font-size: 1.15em; }

.chat-bubble ul, .chat-bubble ol { padding-left: 1.4rem; margin: 0.4em 0 0.8em 0; }
.chat-bubble li { margin-bottom: 4px; }
.chat-bubble blockquote {
    border-left: 4px solid var(--accent); padding-left: 14px; margin: 0.6em 0; opacity: 0.92;
}
.chat-bubble hr { border: none; border-top: 1px solid var(--border); margin: 14px 0 10px 0; }
.chat-bubble a { color: var(--link); text-decoration: underline; text-underline-offset: 3px; }
.chat-row.user .chat-bubble a { color: #FFFFFF; }

.chat-bubble pre {
    background: var(--code-bg); border: 1px solid var(--border);
    padding: 14px 16px; border-radius: 14px; overflow-x: auto; max-width: 100%;
}
.chat-bubble pre code { background: transparent; padding: 0; font-size: 13.5px; line-height: 1.6; }
.chat-bubble code {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    background: var(--code-bg); padding: 2px 6px; border-radius: 6px; font-size: 0.88em;
}

.chat-bubble table { width: 100%; border-collapse: collapse; display: block; overflow-x: auto; margin: 0.6em 0; }
.chat-bubble th, .chat-bubble td { border: 1px solid var(--border); padding: 8px 12px; text-align: left; }
.chat-bubble th { font-weight: 700; background: var(--surface-strong); }

.typing { display: inline-flex; gap: 6px; padding: 6px 2px; }
.typing span {
    width: 8px; height: 8px; border-radius: 50%;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    animation: bounce 1.2s infinite ease-in-out;
}
.typing span:nth-child(2) { animation-delay: 0.15s; }
.typing span:nth-child(3) { animation-delay: 0.30s; }
@keyframes bounce {
    0%, 60%, 100% { transform: translateY(0); opacity: 0.45; }
    30%           { transform: translateY(-6px); opacity: 1; }
}

.welcome-wrap { text-align: center; margin-top: 40px; margin-bottom: 26px; }
.welcome-orb {
    width: 76px; height: 76px; margin: 0 auto 22px auto; border-radius: 24px;
    display: flex; align-items: center; justify-content: center; font-size: 36px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    box-shadow: 0 14px 40px rgba(124, 58, 237, 0.50);
    animation: float 4s ease-in-out infinite;
}
@keyframes float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
.welcome-title {
    font-size: 44px; font-weight: 800; letter-spacing: -1.8px; line-height: 1.1;
    background: linear-gradient(90deg, var(--accent), var(--accent-2));
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent; margin-bottom: 12px;
}
.welcome-subtitle { font-size: 17px; color: var(--muted); }

.stButton > button {
    background: var(--surface) !important; color: var(--text) !important;
    border: 1px solid var(--border) !important; border-radius: 16px !important;
    padding: 14px 16px !important; font-weight: 500 !important;
    transition: all 0.2s ease; box-shadow: none !important;
}
.stButton > button:hover {
    background: var(--surface-strong) !important; border-color: var(--accent) !important;
    color: var(--accent) !important; transform: translateY(-2px); box-shadow: var(--shadow) !important;
}
.stButton > button:active { transform: translateY(0) scale(0.98); }

[data-testid="stSidebar"] .stButton > button {
    background: linear-gradient(135deg, var(--accent), var(--accent-2)) !important;
    color: #FFFFFF !important; border: none !important; font-weight: 600 !important;
}
[data-testid="stSidebar"] .stButton > button:hover { color: #FFFFFF !important; filter: brightness(1.1); }

[data-testid="stDownloadButton"] > button {
    background: var(--surface) !important; color: var(--text) !important;
    border: 1px solid var(--border) !important; border-radius: 14px !important;
}
[data-testid="stDownloadButton"] > button:hover {
    border-color: var(--accent) !important; color: var(--accent) !important;
}

button:focus-visible, a:focus-visible {
    outline: 2px solid var(--accent-2) !important; outline-offset: 2px;
}

[data-testid="stBottom"], [data-testid="stBottom"] > div,
[data-testid="stBottom"] > div > div, [data-testid="stBottomBlockContainer"] {
    background: transparent !important;
}
[data-testid="stChatInput"] {
    background: var(--input-bg) !important; border: 1.5px solid var(--border) !important;
    border-radius: 22px !important; box-shadow: var(--shadow) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
[data-testid="stChatInput"]:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.25), var(--shadow) !important;
}
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] > div > div {
    background: transparent !important; border-radius: 22px !important;
}
[data-testid="stChatInput"] textarea, [data-testid="stChatInput"] textarea:focus,
[data-testid="stChatInput"] textarea:focus-visible {
    border: none !important; outline: none !important; box-shadow: none !important;
    background: transparent !important; color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important; caret-color: var(--accent) !important;
    font-size: 15.5px !important;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: var(--muted) !important; -webkit-text-fill-color: var(--muted) !important; opacity: 1 !important;
}
[data-testid="stChatInput"] button {
    background: linear-gradient(135deg, var(--accent), var(--accent-2)) !important;
    color: #FFFFFF !important; border: none !important; border-radius: 14px !important;
}
[data-testid="stChatInput"] button:hover { filter: brightness(1.12); }

.conv-title { margin: 20px 0 8px 2px; }

[data-testid="stSidebar"] [class*="st-key-thread_"] .stButton > button {
    background: transparent !important; color: var(--text) !important;
    border: 1px solid transparent !important; border-radius: 12px !important;
    padding: 8px 10px !important; font-size: 13.5px !important; height: auto !important; font-weight: 500 !important;
    justify-content: flex-start !important; text-align: left !important;
}
[data-testid="stSidebar"] [class*="st-key-thread_"] .stButton > button p {
    white-space: normal; overflow-wrap: anywhere; text-align: left; width: 100%; line-height: 1.5;
}
[data-testid="stSidebar"] [class*="st-key-thread_"] .stButton > button:hover {
    background: var(--surface-strong) !important; border-color: var(--border) !important;
    color: var(--text) !important; transform: none; filter: none;
}
[data-testid="stSidebar"] [class*="st-key-thread_active_"] .stButton > button {
    background: var(--surface-strong) !important; border-color: var(--accent) !important;
}

hr { border-color: var(--border) !important; }
::-webkit-scrollbar { width: 8px; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 10px; }

@media (max-width: 768px) {
    .block-container { padding-left: 1rem; padding-right: 1rem; }
    .chat-row.user .chat-bubble { max-width: 85%; }
    .chat-row.assistant .chat-bubble { max-width: 92%; }
    .welcome-title { font-size: 32px; }
    .welcome-wrap { margin-top: 30px; }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""

st.markdown("<style>:root {" + theme + "}\n" + STATIC_CSS + "</style>", unsafe_allow_html=True)


ALLOWED_TAGS = [
    "p", "br", "hr", "strong", "b", "em", "i", "del", "s",
    "h1", "h2", "h3", "h4", "ul", "ol", "li", "blockquote",
    "pre", "code", "table", "thead", "tbody", "tr", "th", "td", "a",
]
ALLOWED_ATTRIBUTES = {
    "a": ["href", "title"],
    "code": ["class"],
    "th": ["align"],
    "td": ["align"],
}


def to_safe_html(content):
    html_content = markdown.markdown(
        str(content), extensions=["fenced_code", "tables", "nl2br"]
    )
    return bleach.clean(
        html_content,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=["http", "https", "mailto"],
        strip=True,
    )


def wrap_row(role, inner_html, extra_class=""):
    avatar = "🪄" if role == "assistant" else "🙂"
    return (
        f'<div class="chat-row {role} {extra_class}">'
        f'<div class="avatar {role}">{avatar}</div>'
        f'<div class="chat-bubble">{inner_html}</div>'
        f"</div>"
    )


def render_message(role, content, container=None, extra_class=""):
    html = wrap_row(role, to_safe_html(content), extra_class)
    (container or st).markdown(html, unsafe_allow_html=True)


def render_typing(container):
    container.markdown(
        wrap_row("assistant", '<div class="typing"><span></span><span></span><span></span></div>', "new"),
        unsafe_allow_html=True,
    )


def token_stream(user_input, config):
    for chunk, _meta in chatbot.stream(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
        stream_mode="messages",
    ):
        if not isinstance(chunk, AIMessageChunk):
            continue
        text = extract_text(chunk.content)
        if text:
            yield text



CONFIG = {"configurable": {"thread_id": st.session_state["thread_id"]}}

typed_input = st.chat_input("Ask me anything...")
user_input = typed_input or st.session_state.get("pending_prompt")
st.session_state["pending_prompt"] = None

history = st.session_state["message_history"]

if not history and not user_input:
    st.markdown(
        """
<div class="welcome-wrap">
<div class="welcome-orb">🪄</div>
<div class="welcome-title">How can I help you today?</div>
<div class="welcome-subtitle">Ask me anything. Let's explore together</div>
</div>
""",
        unsafe_allow_html=True,
    )

for message in history:
    render_message(
        message["role"],
        message["content"],
        extra_class="error" if message.get("error") else "",
    )

if history and history[-1].get("error"):
    if st.button("↻  Retry", key="retry"):
        failed_prompt = history[-2]["content"]
        del history[-2:]
        st.session_state["pending_prompt"] = failed_prompt
        st.rerun()

if user_input:
    if st.session_state["thread_id"] not in st.session_state["threads"]:
        st.session_state["threads"].insert(0, st.session_state["thread_id"])

    history.append({"role": "user", "content": user_input})
    render_message("user", user_input, extra_class="new")

    placeholder = st.empty()
    render_typing(placeholder)

    streamed_text = ""
    failed = False

    try:
        for piece in token_stream(user_input, CONFIG):
            for word in re.split(r"(\s+)", piece):
                if not word:
                    continue
                streamed_text += word
                render_message("assistant", streamed_text + " ▌", container=placeholder)
                time.sleep(STREAM_DELAY)
    except Exception as error:
        print("Streaming error:", error)
        failed = True

    final_text = streamed_text
    is_error = failed

    # The backend flags its own failure replies, so read that flag from saved state
    if not failed:
        try:
            state = chatbot.get_state(CONFIG)
            last = state.values["messages"][-1]
            saved_text = extract_text(last.content).strip()
            if saved_text:
                final_text = saved_text
            is_error = bool(last.additional_kwargs.get("error"))
        except Exception as error:
            print("Could not read final state:", error)

    if not final_text.strip():
        final_text, is_error = "I couldn't generate a response. Please try again.", True

    if failed and not streamed_text.strip():
        final_text = "**Couldn't get a response.** Check your connection or API key, then select Retry."

    entry = {"role": "assistant", "content": final_text}
    if is_error:
        entry["error"] = True
    history.append(entry)

    # Rerun so the sidebar count and Retry button match the new state
    st.rerun()
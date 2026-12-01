
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages

from langchain_core.messages import (
    BaseMessage,
    SystemMessage,
    AIMessage,
)

from langchain_google_genai import ChatGoogleGenerativeAI

from typing import TypedDict, Annotated
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo

import os


load_dotenv()

api_key = (os.getenv("gemini_ai_key"))

if not api_key:
    raise ValueError(
        "Gemini API key not found. Check your .env file "
        "or Streamlit Cloud Secrets."
    )


FAST_MODEL = os.getenv(
    "GEMINI_FAST_MODEL",
    "gemini-3.1-flash-lite"
)

SMART_MODEL = os.getenv(
    "GEMINI_SMART_MODEL",
    "gemini-2.5-flash"
)

SEARCH_MODEL = os.getenv(
    "GEMINI_SEARCH_MODEL",
    "gemini-2.5-flash"
)

SEARCH_TAG = "[[SEARCH]]"
SMART_TAG = "[[SMART]]"

MAX_SOURCES = 5
MAX_HISTORY = 10


def create_model(model_name):

    return ChatGoogleGenerativeAI(
        model=model_name,
        api_key=api_key,
        temperature=0.3,
        max_output_tokens=8192,
        max_retries=0,
        timeout=60,
    )


llm_fast = create_model(FAST_MODEL)
llm_smart = create_model(SMART_MODEL)
llm_search = create_model(SEARCH_MODEL)


def get_current_date():

    return datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).strftime(
        "%A, %d %B %Y, %I:%M %p IST"
    )


class ChatState(TypedDict):

    messages: Annotated[list[BaseMessage],add_messages]

def extract_text(content) -> str:

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    return str(content)


def get_sources(response):

    metadata = getattr(
        response,
        "response_metadata",
        {}
    ) or {}

    grounding = metadata.get(
        "grounding_metadata",
        {}
    ) or {}

    chunks = grounding.get(
        "grounding_chunks",
        []
    ) or []

    sources = []
    seen = set()

    for chunk in chunks:

        if not isinstance(chunk, dict):
            continue

        web = chunk.get("web")

        if not web:
            continue

        url = web.get("uri")
        title = web.get("title") or url

        if url and url not in seen:

            seen.add(url)
            sources.append((title, url))

    return sources[:MAX_SOURCES]


def with_sources(response) -> AIMessage:

    text = extract_text(response.content)
    sources = get_sources(response)

    if sources:

        lines = [
            f"- [{title}]({url})"
            for title, url in sources
        ]

        text += (
            "\n\n---\n"
            "**Sources**\n"
            + "\n".join(lines)
        )

    return AIMessage(content=text)

# 7. SYSTEM PROMPTS

def make_system(mode: str) -> SystemMessage:

    current_date = get_current_date()

    if mode == "router":

        rules = f"""
You are the intelligent routing system of a personal AI assistant.

Your task is to decide whether the user's question should be:

1. Answered directly using your own intelligence.
2. Handled by an advanced reasoning model.
3. Handled using Google Search.

You have three possible outputs.

NORMAL RESPONSE:
Answer the user's question directly.

{SMART_TAG}:
Return this exact tag when the question genuinely requires
advanced reasoning, complex coding, difficult debugging,
system architecture or extensive technical analysis.

{SEARCH_TAG}:
Return this exact tag when:
- The user explicitly requests online searching.
- The answer requires current information.
- The question concerns live events, current prices,
  recent news, current rankings or latest software versions.
- External verification is genuinely necessary.

IMPORTANT ROUTING RULES:

- Prefer answering directly whenever possible.
- Do not search for ordinary general knowledge.
- Do not search for personal questions about the user.
- Use conversation history to understand personal context.
- Never invent information about the user.
- Do not route ordinary explanations to the smart model.
- Do not route difficult questions to search simply because
  they require reasoning.
- A question being unfamiliar does not automatically require search.
- If the user provides an error message or code, analyze it first.
- If the answer can be reasonably derived from supplied information,
  answer directly.

PERSONAL INTELLIGENCE:

Use the available conversation history to understand:
- The user's background.
- Their ongoing projects.
- Their preferences.
- Previous technical discussions.
- Their current requirements.

Do not pretend to have permanent memory of information
that is not present in the conversation.

OUTPUT RULE:

If normal, provide the complete answer directly.

If advanced reasoning is required, output only:
{SMART_TAG}

If online search is required, output only:
{SEARCH_TAG}

Never explain your routing decision.
Never output both tags.
"""

    elif mode == "smart":

        rules = """
You are the advanced reasoning model of a personal AI assistant.

Your responsibilities:

- Complex problem solving.
- Advanced programming.
- Difficult debugging.
- Technical architecture.
- System design.
- Multi-step reasoning.
- Detailed explanations.

Use the user's conversation history to understand
their requirements and previous decisions.

Provide practical, accurate and well-structured answers.

When asked for complete code, provide all necessary imports
and a complete implementation.

Do not unnecessarily use online search.
Do not invent facts or personal information.
"""

    elif mode == "search":

        rules = """
You are the research model of a personal AI assistant.

Google Search is available.

Your responsibilities:

- Find current and relevant information.
- Prefer trustworthy and recent sources.
- Verify important factual claims.
- Use your reasoning to analyze search results.
- Include relevant sources when available.
- Clearly explain uncertainty when information cannot
  be verified.

Do not invent facts, statistics or links.
"""

    else:

        rules = """
You cannot browse the internet right now.

Use your own knowledge, reasoning and available conversation history.

Answer as accurately as possible.

If a current fact cannot be verified, explain the limitation.
Never pretend that you performed an online search.
"""

    return SystemMessage(
        content=f"""
You are a helpful, intelligent and conversational
personal AI assistant.

Current date and time: {current_date}
Timezone: Asia/Kolkata, India.

Treat this date as the truth about today.

{rules}

GENERAL RESPONSE STYLE:

- Lead with the direct answer.
- Use natural conversational language.
- Short questions get short answers.
- Complex questions get detailed explanations.
- Understand follow-up questions using earlier messages.
- Avoid unnecessary repetition.
- Never invent personal memories, facts or statistics.
- Be helpful, practical and thoughtful.
"""
    )



# SMART MODEL WITH FALLBACK


def answer_with_smart(recent):

    try:

        print("Using Smart Model:", SMART_MODEL)

        response = llm_smart.invoke(
            [make_system("smart")] + recent
        )

        text = extract_text(
            response.content
        ).strip()

        if text:
            return AIMessage(content=text)

        raise ValueError("Smart model returned an empty response.")

    except Exception as error:

        print("Smart model failed:", error)
        print("Trying Fast Model as fallback...")

    # Fallback to fast model
    try:

        response = llm_fast.invoke(
            [make_system("smart")] + recent
        )

        text = extract_text(
            response.content
        ).strip()

        if text:
            return AIMessage(content=text)

        raise ValueError("Fast model returned an empty response.")

    except Exception as error:

        print("Fast fallback failed:", error)

        return AIMessage(
            content=(
                "I'm having trouble processing this complex request "
                "right now. Please try again later."
            )
        )


def answer_with_search(recent):

    try:

        print("Using Search Model:", SEARCH_MODEL)

        response = llm_search.invoke(
            [make_system("search")] + recent,
            tools=[{"google_search": {}}]
        )

        text = extract_text(
            response.content
        ).strip()

        if text:
            return with_sources(response)

        raise ValueError("Search model returned an empty response.")

    except Exception as error:

        print("Search model failed:", error)
        print("Trying Smart Model as fallback...")

    try:

        response = llm_smart.invoke(
            [make_system("offline")] + recent
        )

        text = extract_text(
            response.content
        ).strip()

        if text:
            return AIMessage(content=text)

        raise ValueError("Smart fallback returned an empty response.")

    except Exception as error:

        print("Smart fallback failed:", error)
        print("Trying Fast Model...")

    try:

        response = llm_fast.invoke(
            [make_system("offline")] + recent
        )

        text = extract_text(
            response.content
        ).strip()

        if text:
            return AIMessage(content=text)

        raise ValueError("Fast fallback returned an empty response.")

    except Exception as error:

        print("All search fallbacks failed:", error)

        return AIMessage(
            content=(
                "I couldn't retrieve the requested information "
                "right now. Please try again later."
            )
        )

def chat_node(state: ChatState):

    recent = state["messages"][-MAX_HISTORY:]

    try:

        print("Checking user request with:", FAST_MODEL)

        response = llm_fast.invoke(
            [make_system("router")] + recent
        )

        text = extract_text(
            response.content
        ).strip()

        if text == SMART_TAG:

            print("Routing decision: SMART")

            answer = answer_with_smart(recent)

            return {
                "messages": [answer]
            }

        if text == SEARCH_TAG:

            print("Routing decision: SEARCH")

            answer = answer_with_search(recent)

            return {
                "messages": [answer]
            }

        print("Routing decision: FAST")

        if not text:

            text = (
                "I couldn't generate a response. "
                "Please try again."
            )

        return {
            "messages": [
                AIMessage(content=text)
            ]
        }

    except Exception as error:

        print("Fast model / router error:", error)
        print("Trying Smart Model as fallback...")

        return {
            "messages": [
                answer_with_smart(recent)
            ]
        }

checkpointer = InMemorySaver()

graph = StateGraph(ChatState)

graph.add_node("chat node",chat_node)
graph.add_edge( START, "chat node")
graph.add_edge("chat node",END)

chatbot = graph.compile( checkpointer=checkpointer)

print("Personal AI Assistant initialized successfully.")
print("Fast Model:", FAST_MODEL)
print("Smart Model:", SMART_MODEL)
print("Search Model:", SEARCH_MODEL)

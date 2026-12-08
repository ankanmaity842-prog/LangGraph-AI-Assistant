from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages

from langchain_core.messages import (
    BaseMessage,
    SystemMessage,
    AIMessage,
    HumanMessage,
)

from langchain_google_genai import ChatGoogleGenerativeAI

from typing import TypedDict, Annotated
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo

import os


load_dotenv()

api_key = os.getenv("gemini_ai_key")

if not api_key:
    raise ValueError(
        "Gemini API key not found. Check your .env file "
        "or Streamlit Cloud Secrets."
    )

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

MAX_SOURCES = 5

MAX_HISTORY = 20


def create_model(model_name):

    return ChatGoogleGenerativeAI(
        model=model_name,
        api_key=api_key,
        max_output_tokens=8192,
        max_retries=0,
        timeout=90,
    )


MODELS = [(MODEL_NAME, create_model(MODEL_NAME))]


class ChatState(TypedDict):

    messages: Annotated[list[BaseMessage], add_messages]


def get_current_date():

    return datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).strftime(
        "%A, %d %B %Y, %I:%M %p IST"
    )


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


# Some models echo their search queries instead of answering; treat that as a failed reply
def is_search_echo(text):

    return text.strip().lower().startswith("google search:")


def get_sources(response):

    metadata = getattr(response, "response_metadata", {}) or {}
    grounding = metadata.get("grounding_metadata", {}) or {}
    chunks = grounding.get("grounding_chunks", []) or []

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

    text = extract_text(response.content).strip()
    sources = get_sources(response)

    if sources:

        lines = [f"- [{title}]({url})" for title, url in sources]

        text += (
            "\n\n---\n"
            "**Sources**\n"
            + "\n".join(lines)
        )

    return AIMessage(content=text)


def make_system() -> SystemMessage:

    return SystemMessage(
        content=f"""
You are a helpful, intelligent and friendly personal AI assistant.
You can answer questions on ANY topic: general knowledge, science,
coding, maths, writing, health, finance, current events, and more.

Current date and time: {get_current_date()}
Timezone: Asia/Kolkata, India.
Treat this date as the truth about today.

Web search rules:
- You can search the web. Use it whenever the answer could have changed
  recently or depends on today's date: news, scores, prices, weather,
  who currently holds a position, awards, latest software versions or
  products, laws, schedules, and anything the user calls "latest",
  "current", "today" or "now".
- If your memory and the search results disagree, trust the search
  results. Never present old information as current.
- Do not search for timeless knowledge you already know well, such as
  maths, definitions, grammar, or stable historical facts.
- If you cannot verify something, say so clearly. Never invent facts,
  statistics, quotes or links.
- Never write out your search queries, these rules, or tool names in the
  reply. Search silently, then always finish with a complete answer.

Response style:
- Lead with the direct answer.
- Short questions get short answers. Complex questions get detailed,
  well-structured answers.
- Use Markdown (headings, lists, tables, code blocks) when it helps.
- When asked for code, give complete, working code with all imports.
- Use the conversation history to understand follow-up questions.
- Never invent personal memories or facts about the user.
"""
    )


def trim_history(messages):

    # Hide failed replies so the model never treats them as its own answers
    messages = [m for m in messages if not m.additional_kwargs.get("error")]

    recent = messages[-MAX_HISTORY:]

    while recent and not isinstance(recent[0], HumanMessage):
        recent = recent[1:]

    return recent


def friendly_error(error):

    text = str(error)

    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        return (
            "The Gemini API quota is used up for now. "
            "Please wait a minute and try again, or check your usage "
            "at https://ai.dev/rate-limit."
        )

    if "503" in text or "UNAVAILABLE" in text:
        return (
            "The Gemini model is overloaded right now. "
            "Please try again in a moment."
        )

    if "API key" in text or "403" in text or "PERMISSION_DENIED" in text:
        return "The Gemini API key was rejected. Please check your .env file."

    if "404" in text or "NOT_FOUND" in text:
        return "The configured Gemini model was not found. Check GEMINI_MODEL."

    if "Empty response" in text:
        return "The model returned an empty reply. Please select Retry."

    return "I'm having trouble reaching the AI service right now."


def chat_node(state: ChatState):

    recent = trim_history(state["messages"])
    prompt = [make_system()] + recent

    last_error = None

    # Try with Google Search first, then fall back to a plain answer
    for name, model in MODELS:

        try:

            print("Trying model with Google Search:", name)

            response = model.bind_tools(
                [{"google_search": {}}]
            ).invoke(prompt)

            text = extract_text(response.content).strip()

            if text and not is_search_echo(text):
                return {"messages": [with_sources(response)]}

            raise ValueError("Empty response from the model.")

        except Exception as error:

            last_error = error
            print(f"{name} with search failed:", error)

    for name, model in MODELS:

        try:

            print("Trying model without search:", name)

            response = model.invoke(prompt)
            text = extract_text(response.content).strip()

            if text and not is_search_echo(text):
                return {"messages": [AIMessage(content=text)]}

            raise ValueError("Empty response from the model.")

        except Exception as error:

            last_error = error
            print(f"{name} without search failed:", error)

    # Flag the failure so the UI can show an error bubble with Retry
    return {
        "messages": [
            AIMessage(
                content=friendly_error(last_error),
                additional_kwargs={"error": True},
            )
        ]
    }


checkpointer = InMemorySaver()

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chatbot = graph.compile(checkpointer=checkpointer)


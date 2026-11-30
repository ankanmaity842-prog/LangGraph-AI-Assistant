
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo
import os

load_dotenv()

api_key = (os.getenv("gemini_ai_key"))

if not api_key:
    raise ValueError(
        "Gemini API key not found. Please check your .env file "
        "or Streamlit Cloud Secrets."
    )

# Get today's date using Indian Standard Time
def get_current_date():
    return datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).strftime("%A, %d %B %Y")


llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    api_key=api_key
)

llm = llm.bind_tools([
    {"google_search": {}}
])


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState):

    current_date = get_current_date()

    system_message = SystemMessage(
        content=f"""
You are a helpful and intelligent AI assistant.

Today's date is {current_date}.
The current timezone is Asia/Kolkata (India).

Instructions:
- Always use the current date provided above.
- Never say today's date is in 2024 or any other outdated year.
- For latest news, current events, recent technology,
  software versions, prices, or changing information,
  use Google Search to find up-to-date information.
- Use reliable and recent sources whenever possible.
- Do not present old information as current.
- If current information cannot be verified, say so clearly.
- For general knowledge questions, answer normally.
- Give clear, natural and helpful responses.
"""
    )

    messages = [system_message] + state["messages"]

    response = llm.invoke(messages)

    return {"messages": [response]}


checkpointer = InMemorySaver()

graph = StateGraph(ChatState)

graph.add_node("chat node", chat_node)
graph.add_edge(START, "chat node")
graph.add_edge("chat node", END)

chatbot = graph.compile(checkpointer=checkpointer)




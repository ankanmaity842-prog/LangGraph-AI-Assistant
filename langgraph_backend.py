from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage,SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("gemini_ai_key")
llm=ChatGoogleGenerativeAI(model='gemini-3.1-flash-lite',google_api_key=api_key)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage],add_messages]

def chat_node(state: ChatState):

    messages = state["messages"]
    response=llm.invoke(messages)
    return {'messages': [response]}

checkpointer= InMemorySaver()
graph=StateGraph(ChatState)

graph.add_node('chat node',chat_node)
graph.add_edge(START,"chat node")
graph.add_edge('chat node',END)

chatbot=graph.compile(checkpointer=checkpointer)



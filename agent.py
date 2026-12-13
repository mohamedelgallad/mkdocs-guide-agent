"""The MkDocs guide agent: a LangGraph agent with two tools (deliverable 6).

Run:  python agent.py "How do I add a page to the navigation?"
"""
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from vectorstore import search

load_dotenv(".env")
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")


# ------------------------------------------------------------------ tools ---
@tool
def search_mkdocs_docs(query: str) -> str:
    """Search the official MkDocs user guides (installation, writing docs, navigation, configuration
    options in mkdocs.yml, themes, deployment, localization). Use it for any question about how to use
    MkDocs. Returns the most relevant documentation sections with their source file."""
    hits = search(query, k=4)
    return "\n\n---\n\n".join(f"[{h['source']} | {h['section']}]\n{h['text']}" for h in hits)


@tool
def get_time(timezone: str = "UTC") -> str:
    """Get the current date and time. `timezone` is an IANA name such as 'UTC', 'Africa/Cairo' or
    'America/New_York'. Use it whenever the answer depends on today's date, the current year or the time."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except ZoneInfoNotFoundError:
        return f"Unknown timezone '{timezone}'. Use an IANA name like 'Africa/Cairo'."
    return now.strftime(f"%A, %d %B %Y, %H:%M:%S ({timezone}, UTC%z)")


TOOLS = [search_mkdocs_docs, get_time]

SYSTEM_PROMPT = """You are the MkDocs guide, an assistant that helps people use MkDocs, the static site generator for project documentation.

- For questions about MkDocs, call `search_mkdocs_docs` and answer ONLY from the returned documentation. Mention the source file. If the documentation does not cover it, say so instead of guessing.
- When the answer depends on the current date, year or time, call `get_time`. Never guess the date.
- A question can need both tools; call both.
- For greetings or questions about what you can do, answer directly without tools.
- Keep answers short and practical; show `mkdocs.yml` snippets in code blocks when useful."""


# ------------------------------------------------------------------ graph ---
def build_agent(llm=None):
    llm = (llm or ChatGoogleGenerativeAI(model=CHAT_MODEL, temperature=0)).bind_tools(TOOLS)

    def call_model(state: MessagesState):
        return {"messages": [llm.invoke([SystemMessage(SYSTEM_PROMPT)] + state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)              # the LLM decides: answer, or request tool calls
    graph.add_node("tools", ToolNode(TOOLS))         # the harness runs the requested tools
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)   # tool calls -> "tools", otherwise -> END
    graph.add_edge("tools", "agent")                 # tool results go back to the LLM
    return graph.compile()


def ask(agent, question):
    """Run one question and return (final_answer, [tool calls with arguments and results])."""
    result = agent.invoke({"messages": [HumanMessage(question)]})
    calls, outputs = [], {}
    for msg in result["messages"]:
        for tc in getattr(msg, "tool_calls", None) or []:
            calls.append({"id": tc["id"], "tool": tc["name"], "args": tc["args"]})
        if msg.type == "tool":
            outputs[msg.tool_call_id] = msg.content
    for c in calls:
        c["result"] = outputs.get(c.pop("id"), "")
    answer = result["messages"][-1].content
    if isinstance(answer, list):                     # some Gemini models return content blocks
        answer = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in answer)
    return answer, calls


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Hi, what can you help me with?"
    answer, calls = ask(build_agent(), question)
    for c in calls:
        print(f"-> {c['tool']}({c['args']})")
    print(answer)

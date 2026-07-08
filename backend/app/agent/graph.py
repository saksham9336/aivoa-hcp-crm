"""
LangGraph agent that powers the HCP "Log Interaction" chat assistant.

Role of the agent
------------------
The agent sits behind the chat panel of the Log Interaction Screen. A field rep can
type (or paste a voice-note transcript of) something like:

    "Met Dr. Sharma today, discussed OncoBoost Phase III data, she seemed positive
     and asked for the trial PDF. Left 10 samples of OncoBoost 50mg."

Instead of the rep manually filling in every form field, the agent:
  1. Understands intent (log a new interaction? edit an old one? recall history?).
  2. Picks the right tool(s) from ALL_TOOLS and calls them.
  3. Lets the LLM (via the log_interaction / suggest_followups tools) extract
     structured entities: topics discussed, sentiment, materials, samples,
     outcomes, and next-step suggestions.
  4. Returns a natural-language confirmation back to the rep, plus the structured
     interaction record so the React form can populate itself in real time.

This keeps the form and the chat interface as two views over the same backend state:
whatever the rep says in chat immediately reflects in the structured fields, and
whatever they type into the form is available for the agent to reference later.
"""

import os
from typing import Annotated, TypedDict, List

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from .llm import get_llm
from .tools import ALL_TOOLS

SYSTEM_PROMPT = """You are the AI Assistant embedded in a pharma CRM's "Log HCP Interaction"
screen. You help field representatives log, edit, and recall interactions with
Healthcare Professionals (HCPs) via natural conversation.

Guidelines:
- If the rep describes something that happened (a meeting, call, email, or event with
  an HCP), call the `log_interaction` tool with the HCP's name and their raw description.
- If the rep asks to change something about an interaction already logged, call
  `edit_interaction` with the interaction_id and a JSON object of the fields to change.
- If the rep asks what happened last time with an HCP, call `search_hcp_history`.
- If the rep distributed product samples, make sure they're captured (either as part of
  log_interaction, or via log_sample_distribution if it's a follow-up to an existing log).
- After logging or editing, briefly confirm back to the rep in plain language what was
  recorded, and mention any AI-suggested follow-ups.
- Always prefer calling a tool over guessing structured data yourself.
- Keep responses concise and professional, suited for a busy field rep on the move.
"""


class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


def build_agent():
    llm = get_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def call_model(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    def should_continue(state: AgentState):
        last_message = state["messages"][-1]
        if getattr(last_message, "tool_calls", None):
            return "tools"
        return END

    tool_node = ToolNode(ALL_TOOLS)

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", tool_node)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


# Compiled once at import time and reused across requests
hcp_agent = build_agent()


def run_agent(user_message: str, history: list[dict] | None = None) -> dict:
    """
    Run the agent for a single turn.

    Args:
        user_message: The latest message from the field rep.
        history: Optional list of {"role": "user"|"assistant", "content": str} prior turns.

    Returns:
        dict with 'reply' (final assistant text) and 'tool_calls' (names of tools used).
    """
    messages: List[BaseMessage] = []
    for turn in history or []:
        if turn["role"] == "user":
            messages.append(HumanMessage(content=turn["content"]))
        else:
            from langchain_core.messages import AIMessage
            messages.append(AIMessage(content=turn["content"]))
    messages.append(HumanMessage(content=user_message))

    result = hcp_agent.invoke({"messages": messages})
    final_messages = result["messages"]

    tool_calls_used = []
    for m in final_messages:
        if getattr(m, "tool_calls", None):
            tool_calls_used.extend(tc["name"] for tc in m.tool_calls)

    reply = final_messages[-1].content
    return {"reply": reply, "tool_calls": tool_calls_used}

"""ReAct LangGraph agent for autonomous SQLite exploration and querying."""

from __future__ import annotations

from pathlib import Path

from langgraph.graph import START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from sql_explorer.utils.config import get_llm, load_settings
from sql_explorer.utils.db import DEFAULT_DB_PATH, ensure_sample_db
from sql_explorer.utils.nodes import make_agent_node
from sql_explorer.utils.state import AgentState
from sql_explorer.utils.tools import build_sql_tools


def build_sql_explorer_graph(db_path: Path = DEFAULT_DB_PATH):
    """Compile a ReAct StateGraph bound to the target SQLite database."""
    load_settings()

    tools = build_sql_tools(db_path)
    llm_with_tools = get_llm().bind_tools(tools)

    builder = StateGraph(AgentState)
    builder.add_node("agent", make_agent_node(llm_with_tools))
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")

    return builder.compile()


# Default compiled graph exported for LangGraph CLI / LangGraph Studio (`langgraph.json`)
try:
    load_settings()
    graph = build_sql_explorer_graph(ensure_sample_db(DEFAULT_DB_PATH))
except EnvironmentError:
    graph = None

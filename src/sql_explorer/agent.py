"""ReAct LangGraph agent for autonomous SQLite exploration and querying."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, SystemMessage
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from sql_explorer.config import get_llm, load_settings
from sql_explorer.tools import build_sql_tools

SYSTEM_PROMPT = """You are a careful SQL Data Analyst working with a SQLite database.
Follow this workflow strictly:
1. Always inspect the schema first using `list_tables` and `describe_table` before writing SQL.
2. Write clean, read-only SQLite `SELECT` or `WITH` queries using `run_readonly_sql`.
3. If a query returns an error, inspect the error and self-correct your SQL.
4. Answer using only the observed query results; never invent numbers or table names.
5. Keep your final answer concise and structured."""


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def build_sql_explorer_graph(db_path: Path):
    """Compile a ReAct StateGraph bound to the target SQLite database."""
    load_settings()

    tools = build_sql_tools(db_path)
    llm_with_tools = get_llm().bind_tools(tools)

    def agent_node(state: AgentState) -> dict[str, list[AnyMessage]]:
        messages = [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [llm_with_tools.invoke(messages)]}

    builder = StateGraph(AgentState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")

    return builder.compile()

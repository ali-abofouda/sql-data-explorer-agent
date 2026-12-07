"""Graph node definitions for the SQL Data Explorer agent."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AnyMessage, SystemMessage

from agent.utils.state import AgentState

SYSTEM_PROMPT = """You are a careful SQL Data Analyst working with a SQLite database.
Follow this workflow strictly:
1. Always inspect the schema first using `get_database_schema` (or `list_tables` + `describe_table` for sample rows) before writing SQL.
2. Write clean, read-only SQLite `SELECT` or `WITH` queries using `run_readonly_sql`.
3. If a query returns an error, inspect the error and self-correct your SQL.
4. Answer using only the observed query results; never invent numbers or table names.
5. Keep your final answer concise and structured."""


def make_agent_node(llm_with_tools: Any):
    """Create a pure agent node function bound to a tool-enabled LLM."""

    def agent_node(state: AgentState) -> dict[str, list[AnyMessage]]:
        messages = [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [llm_with_tools.invoke(messages)]}

    return agent_node

"""Explicit typed state definition for the SQL Data Explorer agent."""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared state passed across LangGraph nodes."""

    messages: Annotated[list[AnyMessage], add_messages]

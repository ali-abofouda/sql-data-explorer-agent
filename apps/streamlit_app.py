"""Streamlit web UI for the SQL Data Explorer ReAct Agent."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent.graph import build_sql_explorer_graph
from agent.utils.db import DEFAULT_DB_PATH, ensure_sample_db
from agent.utils.tools import build_sql_tools


def _resolve_database() -> Path:
    """Resolve either the built-in sample DB or an uploaded SQLite file."""
    uploaded = st.sidebar.file_uploader(
        "Upload a SQLite database (.db / .sqlite)",
        type=["db", "sqlite", "sqlite3"],
    )
    if uploaded is None:
        return ensure_sample_db(DEFAULT_DB_PATH)

    if "uploaded_db_path" not in st.session_state or (
        st.session_state.get("uploaded_db_name") != uploaded.name
    ):
        tmp_dir = Path(tempfile.mkdtemp(prefix="sql_explorer_"))
        target = tmp_dir / uploaded.name
        target.write_bytes(uploaded.getvalue())
        st.session_state["uploaded_db_path"] = str(target)
        st.session_state["uploaded_db_name"] = uploaded.name

    return Path(st.session_state["uploaded_db_path"])


def _render_sidebar_schema(db_path: Path) -> None:
    """Display discovered tables and columns in the sidebar."""
    st.sidebar.subheader("Database Schema")
    tools = {t.name: t for t in build_sql_tools(db_path)}
    tables: list[str] = tools["list_tables"].invoke({})
    st.sidebar.caption(f"Active DB: `{db_path.name}` ({len(tables)} tables)")

    for table in tables:
        with st.sidebar.expander(table):
            info = tools["describe_table"].invoke({"table_name": table})
            for col in info.get("columns", []):
                pk_tag = " [PK]" if col["primary_key"] else ""
                st.markdown(f"- `{col['name']}` (`{col['type']}`){pk_tag}")


def _render_trace(messages: list[Any]) -> str:
    """Render ReAct tool calls and observations, returning the final AI answer."""
    final_answer = ""
    with st.expander("Agent Reasoning & SQL Trace", expanded=False):
        for msg in messages:
            if isinstance(msg, AIMessage) and msg.tool_calls:
                for tc in msg.tool_calls:
                    st.markdown(f"**Tool Call:** `{tc['name']}`")
                    if tc.get("args"):
                        if "query" in tc["args"]:
                            st.code(tc["args"]["query"], language="sql")
                        else:
                            st.json(tc["args"])
            elif isinstance(msg, ToolMessage):
                st.markdown(f"**Observation (`{msg.name}`):**")
                try:
                    payload = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                except json.JSONDecodeError:
                    payload = msg.content
                if isinstance(payload, dict) and "rows" in payload and payload["rows"]:
                    st.dataframe(payload["rows"], use_container_width=True)
                else:
                    st.json(payload)
            elif isinstance(msg, AIMessage) and msg.content:
                final_answer = str(msg.content)
    return final_answer


def main() -> None:
    st.set_page_config(page_title="SQL Data Explorer Agent", layout="wide")
    st.title("SQL Data Explorer Agent")
    st.caption("Autonomous read-only SQLite exploration powered by LangGraph ReAct.")

    db_path = _resolve_database()
    _render_sidebar_schema(db_path)

    st.sidebar.subheader("Sample Questions")
    sample_questions = [
        "Which city generated the highest completed order revenue, and what is the top-selling product by quantity?",
        "List all cancelled orders with customer name, city, and product details.",
        "Show total revenue and order count per product category.",
    ]
    selected_sample = None
    for idx, q in enumerate(sample_questions):
        if st.sidebar.button(q, key=f"sample_{idx}", use_container_width=True):
            selected_sample = q

    if "history" not in st.session_state:
        st.session_state["history"] = []

    for item in st.session_state["history"]:
        with st.chat_message("user"):
            st.markdown(item["question"])
        with st.chat_message("assistant"):
            _render_trace(item["messages"])
            st.markdown(item["answer"])

    prompt = st.chat_input("Ask a question about your database...") or selected_sample
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Exploring schema and running read-only SQL..."):
                graph = build_sql_explorer_graph(db_path)
                result = graph.invoke(
                    {"messages": [HumanMessage(content=prompt)]},
                    config={"recursion_limit": 24},
                )
            answer = _render_trace(result["messages"])
            st.markdown(answer)

        st.session_state["history"].append(
            {"question": prompt, "messages": result["messages"], "answer": answer}
        )


if __name__ == "__main__":
    main()

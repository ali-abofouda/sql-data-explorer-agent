"""Polished Streamlit web UI for the SQL Data Explorer ReAct Agent."""

from __future__ import annotations

import html
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from agent.graph import build_sql_explorer_graph
from agent.utils.config import load_settings
from agent.utils.db import DEFAULT_DB_PATH, ensure_sample_db, execute_readonly_query
from agent.utils.tools import build_sql_tools

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #131926 0%, #0F172A 100%);
        border: 1px solid rgba(16, 185, 129, 0.28);
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 700;
        color: #F9FAFB;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .hero-subtitle {
        color: #9CA3AF;
        font-size: 0.92rem;
        margin-top: 0.35rem;
        margin-bottom: 0.7rem;
    }
    .status-pill {
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 600;
        color: #34D399;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-radius: 999px;
        padding: 0.2rem 0.7rem;
        margin-right: 0.45rem;
    }
    .kpi-card {
        background: #131926;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 1rem;
    }
    .kpi-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #9CA3AF;
        margin-bottom: 0.25rem;
    }
    .kpi-value {
        font-size: 1.18rem;
        font-weight: 600;
        color: #F3F4F6;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .trace-step {
        border-left: 3px solid #10B981;
        padding-left: 0.75rem;
        margin: 0.6rem 0 0.35rem 0;
        font-size: 0.88rem;
        color: #D1D5DB;
    }
    div.stButton > button {
        border-radius: 8px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        text-align: left;
        transition: border-color 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #10B981;
    }
</style>
"""


def _resolve_database() -> Path:
    """Resolve either the built-in sample DB or an uploaded SQLite file."""
    source = st.sidebar.radio(
        "Database Source",
        options=["Built-in Sample (ecommerce.db)", "Upload SQLite File"],
        index=0,
    )
    if source == "Built-in Sample (ecommerce.db)":
        return ensure_sample_db(DEFAULT_DB_PATH)

    uploaded = st.sidebar.file_uploader(
        "Upload .db / .sqlite file",
        type=["db", "sqlite", "sqlite3"],
    )
    if uploaded is None:
        st.sidebar.info("No file uploaded yet; using sample ecommerce.db.")
        return ensure_sample_db(DEFAULT_DB_PATH)

    if st.session_state.get("uploaded_db_name") != uploaded.name:
        tmp_dir = Path(tempfile.mkdtemp(prefix="sql_explorer_"))
        target = tmp_dir / uploaded.name
        target.write_bytes(uploaded.getvalue())
        st.session_state["uploaded_db_path"] = str(target)
        st.session_state["uploaded_db_name"] = uploaded.name

    return Path(st.session_state["uploaded_db_path"])


def _get_schema_summary(db_path: Path) -> tuple[list[str], dict[str, dict[str, Any]], int]:
    """Fetch table names, column metadata, and total row count."""
    tools = {t.name: t for t in build_sql_tools(db_path)}
    tables: list[str] = tools["list_tables"].invoke({})
    metadata: dict[str, dict[str, Any]] = {}
    total_rows = 0

    for table in tables:
        info = tools["describe_table"].invoke({"table_name": table})
        count_rows = execute_readonly_query(
            db_path, f"SELECT COUNT(*) AS row_count FROM {table}"
        )
        row_count = int(count_rows[0]["row_count"]) if count_rows else 0
        total_rows += row_count
        metadata[table] = {
            "columns": info.get("columns", []),
            "row_count": row_count,
        }
    return tables, metadata, total_rows


def _render_hero() -> None:
    """Render styled top header banner."""
    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-title">SQL Data Explorer Agent</div>
            <div class="hero-subtitle">
                Autonomous, self-correcting SQLite analytics powered by LangGraph ReAct
            </div>
            <span class="status-pill">Read-Only Guardrails Active</span>
            <span class="status-pill">Self-Correcting SQL Loop</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_kpis(db_path: Path, tables: list[str], total_rows: int) -> None:
    """Display styled KPI cards."""
    active_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    cards = [
        ("Active Database", db_path.name),
        ("Tables", str(len(tables))),
        ("Total Rows", f"{total_rows:,}"),
        ("LLM Model", active_model),
    ]
    cols = st.columns(4)
    for col, (label, value) in zip(cols, cards):
        col.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">{html.escape(label)}</div>
                <div class="kpi-value" title="{html.escape(value)}">{html.escape(value)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _maybe_render_chart(df: pd.DataFrame) -> None:
    """Render a quick bar chart when query output has >=2 rows with label + numeric columns."""
    if len(df) < 2 or len(df.columns) < 2:
        return
    num_cols = df.select_dtypes(include="number").columns.tolist()
    non_num_cols = [c for c in df.columns if c not in num_cols]
    if num_cols and non_num_cols:
        chart_df = df[[non_num_cols[0], num_cols[0]]].set_index(non_num_cols[0])
        st.bar_chart(chart_df, color="#10B981")


def _render_trace_and_tables(
    messages: list[Any], key_prefix: str
) -> tuple[str, list[dict[str, Any]] | None]:
    """Render ReAct tool calls, SQL blocks, and data tables; return final answer and last rows."""
    final_answer = ""
    last_rows: list[dict[str, Any]] | None = None
    step_num = 0

    with st.expander("Agent Reasoning & SQL Trace", expanded=False):
        for msg in messages:
            if isinstance(msg, AIMessage) and msg.tool_calls:
                for tc in msg.tool_calls:
                    step_num += 1
                    st.markdown(
                        f'<div class="trace-step"><strong>Step {step_num}</strong> — <code>{html.escape(tc["name"])}</code></div>',
                        unsafe_allow_html=True,
                    )
                    args = tc.get("args") or {}
                    if "query" in args:
                        st.code(args["query"], language="sql")
                    elif args:
                        st.json(args)
            elif isinstance(msg, ToolMessage):
                try:
                    payload = (
                        json.loads(msg.content)
                        if isinstance(msg.content, str)
                        else msg.content
                    )
                except json.JSONDecodeError:
                    payload = msg.content

                if isinstance(payload, dict) and "error" in payload:
                    st.error(payload["error"])
                elif isinstance(payload, dict) and "rows" in payload:
                    rows = payload["rows"]
                    if rows:
                        last_rows = rows
                        st.dataframe(rows, use_container_width=True)
                    else:
                        st.info("Query returned 0 rows.")
                else:
                    st.json(payload)
            elif isinstance(msg, AIMessage) and msg.content:
                final_answer = str(msg.content)

    if last_rows:
        df = pd.DataFrame(last_rows)
        _maybe_render_chart(df)
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Query Results (CSV)",
            data=csv_bytes,
            file_name="query_results.csv",
            mime="text/csv",
            key=f"dl_{key_prefix}",
        )

    return final_answer, last_rows


def _render_schema_tab(
    db_path: Path, tables: list[str], metadata: dict[str, dict[str, Any]]
) -> None:
    """Render interactive table inspector and read-only SQL playground."""
    if not tables:
        st.warning("No tables found in this database.")
        return

    selected_table = st.selectbox("Inspect Table", options=tables)
    table_meta = metadata[selected_table]
    st.caption(f"Row count: {table_meta['row_count']:,}")

    col_left, col_right = st.columns([1, 2])
    with col_left:
        st.markdown("**Columns**")
        st.dataframe(table_meta["columns"], use_container_width=True)
    with col_right:
        st.markdown("**Sample Rows (First 20)**")
        preview = execute_readonly_query(
            db_path, f"SELECT * FROM {selected_table}", max_rows=20
        )
        st.dataframe(preview, use_container_width=True)

    st.divider()
    st.subheader("Read-Only SQL Playground")
    sql_input = st.text_area(
        "Run a manual SELECT / WITH query (protected by read-only guardrails):",
        value=f"SELECT * FROM {selected_table} LIMIT 10;",
        height=100,
    )
    if st.button("Execute SQL", type="primary"):
        try:
            rows = execute_readonly_query(db_path, sql_input, max_rows=50)
            st.success(f"Returned {len(rows)} rows.")
            if rows:
                st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Blocked or invalid query: {exc}")


def main() -> None:
    load_settings()
    st.set_page_config(page_title="SQL Data Explorer Agent", layout="wide")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    _render_hero()

    db_path = _resolve_database()
    tables, metadata, total_rows = _get_schema_summary(db_path)

    if st.session_state.get("active_db_key") != str(db_path):
        st.session_state["active_db_key"] = str(db_path)
        st.session_state["latest"] = None
        st.session_state["history"] = []

    st.sidebar.divider()
    recursion_limit = st.sidebar.slider(
        "Max ReAct Steps", min_value=12, max_value=50, value=24, step=2
    )

    if st.sidebar.button("Clear Results", use_container_width=True):
        st.session_state["latest"] = None
        st.session_state["history"] = []
        st.rerun()

    st.sidebar.divider()
    st.sidebar.subheader("Sample Questions")
    sample_questions = [
        "Which city generated the highest completed order revenue, and what is the top-selling product by quantity?",
        "Show total revenue and order count per product category for completed orders.",
        "List all cancelled orders with customer name, city, and product details.",
        "Rank customers by total completed spend from highest to lowest.",
    ]
    selected_sample = None
    for idx, q in enumerate(sample_questions):
        if st.sidebar.button(q, key=f"sample_{idx}", use_container_width=True):
            selected_sample = q

    _render_kpis(db_path, tables, total_rows)

    tab_chat, tab_schema = st.tabs(["Ask & Explore", "Schema & SQL Playground"])

    with tab_schema:
        _render_schema_tab(db_path, tables, metadata)

    with tab_chat:
        if "history" not in st.session_state:
            st.session_state["history"] = []
        if "latest" not in st.session_state:
            st.session_state["latest"] = None

        prompt = st.chat_input("Ask an analytics question about your database...") or selected_sample
        if prompt:
            # Archive previous result before running the new query so the main view stays clean
            if st.session_state["latest"] is not None:
                st.session_state["history"].insert(0, st.session_state["latest"])
                st.session_state["latest"] = None

            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                try:
                    with st.spinner("Inspecting schema and running read-only SQL..."):
                        graph = build_sql_explorer_graph(db_path)
                        result = graph.invoke(
                            {"messages": [HumanMessage(content=prompt)]},
                            config={"recursion_limit": recursion_limit},
                        )
                    answer, _ = _render_trace_and_tables(
                        result["messages"],
                        key_prefix=f"latest_{len(st.session_state['history'])}",
                    )
                    st.markdown(answer)
                    st.session_state["latest"] = {
                        "question": prompt,
                        "messages": result["messages"],
                        "answer": answer,
                    }
                except GraphRecursionError:
                    st.warning(
                        f"Reached Max ReAct Steps ({recursion_limit}). "
                        "Increase 'Max ReAct Steps' in the sidebar and try again."
                    )
        elif st.session_state["latest"] is not None:
            latest = st.session_state["latest"]
            with st.chat_message("user"):
                st.markdown(latest["question"])
            with st.chat_message("assistant"):
                _render_trace_and_tables(latest["messages"], key_prefix="latest_cached")
                st.markdown(latest["answer"])

        if st.session_state["history"] and st.toggle(
            f"Show Previous Queries ({len(st.session_state['history'])})", value=False
        ):
            for idx, item in enumerate(st.session_state["history"]):
                with st.container(border=True):
                    st.markdown(f"**Q:** {item['question']}")
                    st.markdown(item["answer"])
                    _render_trace_and_tables(item["messages"], key_prefix=f"hist_{idx}")


if __name__ == "__main__":
    main()

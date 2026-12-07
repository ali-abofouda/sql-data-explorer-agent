"""CLI entry point for the SQL Data Explorer ReAct Agent."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.messages import HumanMessage

from agent.graph import build_sql_explorer_graph
from agent.utils.db import DEFAULT_DB_PATH, ensure_sample_db


def run_query(graph, question: str, recursion_limit: int = 24) -> None:
    """Invoke the compiled ReAct graph and print tool trace + final answer."""
    result = graph.invoke(
        {"messages": [HumanMessage(content=question)]},
        config={"recursion_limit": recursion_limit},
    )
    for msg in result["messages"]:
        msg.pretty_print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Explore and query any SQLite database using a LangGraph ReAct agent."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database (defaults to auto-generated sample ecommerce.db).",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="Single question to run. If omitted, starts an interactive loop.",
    )
    args = parser.parse_args()

    db_path = args.db
    if db_path == DEFAULT_DB_PATH:
        ensure_sample_db(db_path)

    graph = build_sql_explorer_graph(db_path)

    if args.query:
        run_query(graph, args.query)
        return

    print(f"SQL Data Explorer ready (DB: {db_path}). Type 'exit' to quit.")
    while True:
        try:
            question = input("\nAsk> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question or question.lower() in {"exit", "quit"}:
            break
        run_query(graph, question)


if __name__ == "__main__":
    main()

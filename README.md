# SQL Data Explorer Agent

An autonomous, self-correcting **SQLite Data Explorer** built with **LangGraph (`ReAct` Architecture)** following the official `LangGraph` modular layout (`src/` package + `utils/` + `langgraph.json` + decoupled `apps/`).

---

## Project Structure

```text
sql-data-explorer-agent/
├── langgraph.json                 # LangGraph CLI / Studio entrypoints
├── pyproject.toml                 # Package metadata and pytest configuration
├── requirements.txt
├── .env.example
├── data/
│   └── .gitkeep                   # Sample ecommerce.db generated on first run
├── docs/
│   └── IMPLEMENTATION_PLAN.md
├── src/
│   └── sql_explorer/
│       ├── __init__.py
│       ├── agent.py               # Compiles StateGraph and exports `graph`
│       └── utils/
│           ├── config.py          # .env, LangSmith, and LLM provider setup
│           ├── db.py              # Sample DB generator + read-only SQL guardrails
│           ├── nodes.py           # Pure graph node functions and system prompt
│           ├── state.py           # Explicit TypedDict AgentState
│           └── tools.py           # list_tables, describe_table, run_readonly_sql
├── apps/
│   ├── cli.py                     # CLI runner (--query / interactive / --db)
│   └── streamlit_app.py           # Streamlit UI with schema browser & SQL trace
└── tests/
    ├── test_db.py
    └── test_tools.py
```

---

## Architecture

```mermaid
flowchart LR
    START((START)) --> AGENT["agent (LLM + System Prompt)"]
    AGENT -->|tools_condition: tool_calls| TOOLS["ToolNode"]
    AGENT -->|tools_condition: final answer| END((END))
    TOOLS -->|Observe output / SQL error| AGENT
```

### Safety Guardrails (Defense-in-Depth)
1. **Regex & Statement Validation:** Blocks multi-statement queries (`;`) and mutating/admin keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `PRAGMA`, `ATTACH`).
2. **SQLite Read-Only URI Mode:** Opens the database with `?mode=ro` at the driver level.
3. **Recursion Limit:** Bounds the `ReAct` loop (`recursion_limit=24`) to prevent infinite retry cycles.

---

## Quickstart

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment variables
Copy-Item .env.example .env
# Add GROQ_API_KEY (or GOOGLE_API_KEY) and optionally LANGSMITH_API_KEY
```

### Run the Streamlit Web UI

```powershell
$env:PYTHONPATH="src"
streamlit run apps/streamlit_app.py
```

### Run the CLI

```powershell
$env:PYTHONPATH="src"
python apps/cli.py --query "Which city generated the highest completed order revenue, and what is the top-selling product?"
python apps/cli.py
```

### Run Tests

```powershell
pytest -v
```

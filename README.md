# SQL Data Explorer Agent

An autonomous, self-correcting **SQLite Data Explorer** built with **LangGraph (`ReAct` Architecture)**. Given any natural-language analytics question, the agent inspects the database schema, writes read-only SQL queries, observes execution results or SQLite errors, self-corrects when needed, and returns a grounded answer.

---

## Architecture

```mermaid
flowchart LR
    START((START)) --> AGENT["agent (LLM + System Prompt)"]
    AGENT -->|tools_condition: tool_calls| TOOLS["ToolNode"]
    AGENT -->|tools_condition: final answer| END((END))
    TOOLS -->|Observe output / SQL error| AGENT
```

### Core Tools
- `list_tables()`: Discovers all user tables in the target SQLite database.
- `describe_table(table_name)`: Inspects column types, primary keys, and 3 sample rows.
- `run_readonly_sql(query)`: Executes validated `SELECT` / `WITH` queries (capped at 50 rows) and returns structured SQLite errors so the agent can self-correct.

### Safety Guardrails (Defense-in-Depth)
1. **Regex & Statement Validation:** Blocks multi-statement queries (`;`) and mutating/admin keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `PRAGMA`, `ATTACH`).
2. **SQLite Read-Only URI Mode:** Opens the database with `?mode=ro` at the driver level.
3. **Recursion Limit:** Bounds the `ReAct` loop (`recursion_limit=24`) to prevent infinite retry cycles.

---

## Quickstart

```bash
# 1. Clone and enter the project
cd sql-data-explorer-agent

# 2. Create virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Add GROQ_API_KEY (or GOOGLE_API_KEY) and optionally LANGSMITH_API_KEY
```

### Run the Streamlit Web UI

```powershell
$env:PYTHONPATH="src"
streamlit run src/sql_explorer/ui.py
```

### Run a Single Query (Auto-generates sample `data/ecommerce.db`)

```powershell
# PowerShell
$env:PYTHONPATH="src"
python -m sql_explorer.cli --query "Which city generated the highest completed order revenue, and what is the top-selling product?"
```

### Run Interactive Mode or Target Your Own SQLite DB

```powershell
$env:PYTHONPATH="src"
python -m sql_explorer.cli
python -m sql_explorer.cli --db path/to/your_database.db
```

### Run Tests

```bash
pytest -v
```

# المعمارية وتدفق البيانات (`Architecture & Data Flow`)

## 1. المشكلة الهندسية
كيف نمكّن الـ `LLM` من الإجابة عن أسئلة تحليلية معقدة على أي قاعدة بيانات `SQLite` دون أن يعرف جداولها مسبقاً، مع ضمان عدم قدرته على تعديل أو حذف أي بيانات؟

---

## 2. مخطط الرسم البياني (`LangGraph ReAct Topology`)

```mermaid
flowchart LR
    START((START)) --> AGENT["agent (make_agent_node + SYSTEM_PROMPT)"]
    AGENT -->|tools_condition: tool_calls| TOOLS["ToolNode (4 SQL Tools)"]
    AGENT -->|tools_condition: final answer| END((END))
    TOOLS -->|Observe: rows or error dict| AGENT
```

---

## 3. هيكل الحزم وفصل المسؤوليات

```text
sql-data-explorer-agent/
├── .streamlit/config.toml         # الثيم الداكن لواجهة الويب
├── langgraph.json                 # تعريف الرسم البياني لـ LangGraph Studio / CLI
├── pyproject.toml                 # إعدادات الحزمة ومسار pytest
├── agent/
│   ├── graph.py                   # تجميع StateGraph وتصدير `graph`
│   └── utils/
│       ├── config.py              # Pydantic Settings + LangSmith + LLM Factory
│       ├── db.py                  # إنشاء ecommerce.db + دروع القراءة فقط
│       ├── nodes.py               # دالة العقدة النقية وSYSTEM_PROMPT
│       ├── schemas.py             # عقود Pydantic لمدخلات ومخرجات الأدوات
│       ├── state.py               # AgentState(TypedDict) مع add_messages
│       └── tools.py               # تغليف الأدوات وحقن db_path
├── apps/
│   ├── cli.py                     # واجهة سطر الأوامر (--query / تفاعلي / --db)
│   └── streamlit_app.py           # واجهة الويب (KPIs + Trace + Charts + SQL Playground)
└── tests/
    ├── test_config.py
    ├── test_db.py
    ├── test_schemas.py
    └── test_tools.py
```

---

## 4. دورة التنفيذ (`Execution Lifecycle`)
1. **استقبال السؤال:** تمرر واجهة `CLI` أو `Streamlit` رسالة `HumanMessage` مع `recursion_limit` (الافتراضي `24`).
2. **استكشاف المخطط:** يبدأ الوكيل بـ `get_database_schema()` للحصول على كل الجداول والأعمدة في نداء واحد، أو `describe_table()` لرؤية `3` صفوف عينة.
3. **تنفيذ الاستعلام والتصحيح الذاتي:** يستدعي الوكيل `run_readonly_sql(query)`؛ وإذا وقع خطأ في الصياغة أو اسم العمود تعود رسالة الخطأ داخل `ToolMessage` ليصحح الوكيل استعلامه في الدورة التالية.
4. **الإجابة الموثقة:** بمجرد الحصول على الصفوف، يصوغ الوكيل الإجابة النهائية ويتجه عبر `tools_condition` إلى `END`.

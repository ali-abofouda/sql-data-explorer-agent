# الأدوات، عقود البيانات، ودروع الأمان (`Tools, Schemas & Safety Guardrails`)

## 1. طبقات الحماية للقراءة فقط (`Defense-in-Depth`)

في [db.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/sql-data-explorer-agent/agent/utils/db.py)، لا نعتمد على الـ `System Prompt` وحده لمنع التعديل، بل نفرض ثلاث طبقات حتمية:

1. **التحقق النصي (`validate_readonly_sql`):**
   - يرفض الاستعلام الفارغ أو متعدد الجمل (`;` في المنتصف).
   - يشترط أن يبدأ الاستعلام بـ `SELECT` أو `WITH` فقط.
   - يحظر كلمات التعديل والإدارة عبر `FORBIDDEN_SQL_PATTERN`:
     `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `TRUNCATE`, `ATTACH`, `DETACH`, `PRAGMA`, `VACUUM`.
2. **وضع القراءة فقط على مستوى المحرك (`SQLite URI Mode`):**
   - يُفتح الاتصال عبر `sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)`؛ مما يمنع أي كتابة على مستوى محرك `SQLite` نفسه.
3. **حماية الذاكرة والـ `Context`:**
   - سقف النتائج محدد بـ `max_rows=50` عبر `fetchmany(max_rows)`.

---

## 2. عقود البيانات (`Pydantic Schemas`)

في [schemas.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/sql-data-explorer-agent/agent/utils/schemas.py):
- **`DescribeTableInput` و`RunSqlInput`:** تُمرران إلى `@tool(args_schema=...)` لفرض قيود الإدخال (`min_length`) وإنتاج `JSON Schema` دقيق للـ `LLM`.
- **`ColumnInfo` و`SqlQueryResult`:** يضمنان اتساق شكل المخرجات العائدة من الأدوات.

---

## 3. تصميم الأدوات الأربع في [tools.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/sql-data-explorer-agent/agent/utils/tools.py)

تُبنى الأدوات داخل مصنع `build_sql_tools(db_path)` بحيث يبقى `db_path` محقوناً من النظام ولا يستطيع الـ `LLM` تغييره:

| الأداة | الوظيفة | الفائدة التصميمية |
| :--- | :--- | :--- |
| `get_database_schema()` | تجلب أسماء الجداول وأعمدتها في نداء واحد | تقلل خطوات `ReAct` وتحمي `recursion_limit` |
| `list_tables()` | تجلب أسماء جداول المستخدم من `sqlite_master` | استكشاف أولي خفيف |
| `describe_table(table_name)` | تتحقق من `isidentifier()` وتعيد الأعمدة و`3` صفوف عينة | تكشف صيغة القيم الفعلية دون تضخيم الـ `Context` |
| `run_readonly_sql(query)` | تنفذ الاستعلام الآمن وتلتقط `ValueError` و`sqlite3.Error` | تعيد `{"error": ...}` لتفعيل التصحيح الذاتي بدل كسر البرنامج |

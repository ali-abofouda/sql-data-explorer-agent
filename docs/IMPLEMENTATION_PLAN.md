# SQL Data Explorer Agent — خطة البناء والتوثيق المعماري

> **الهدف:** بناء وكيل ذكي (`LangGraph ReAct Agent`) يستكشف أي قاعدة بيانات `SQLite` ذاتياً، يكتب استعلامات `SELECT / WITH` آمنة للقراءة فقط، يصحح أخطاء `SQL` ذاتياً عبر حلقة `Observe -> Reason -> Act`، ويجيب عن الأسئلة التحليلية بدقة.

---

## 1. المشكلة الهندسية وحدود النظام

- **المشكلة:** كيف نجعل الـ `LLM` يحلل قاعدة بيانات لا يعرف جداولها مسبقاً دون السماح له بتنفيذ أوامر تعديل أو حذف (`INSERT`, `UPDATE`, `DELETE`, `DROP`)؟
- **الحل المعماري:**
  1. **اكتشاف المخطط تدريجياً (`Schema Discovery`):** أدوات صغيرة تقرأ أسماء الجداول ثم تفاصيل كل جدول و3 صفوف عينة عند الحاجة فقط (لتوفير الـ `Tokens`).
  2. **دروع القراءة فقط (`Defense-in-Depth`):**
     - التحقق النصي (`Regex`) قبل التنفيذ: السماح بـ `SELECT` / `WITH` فقط، ومنع تعدد الجمل (`;`) والكلمات الخطرة.
     - فتح `SQLite` بوضع القراءة فقط على مستوى المحرك (`?mode=ro`).
     - سقف عدد الصفوف (`LIMIT 50`) وسقف دورات الوكيل (`recursion_limit=24`).
  3. **التصحيح الذاتي (`Self-Correction`):** عند فشل استعلام `SQL` (مثلاً اسم عمود خاطئ)، لا نُنهي البرنامج؛ بل نُعيد رسالة الخطأ كـ `dict` (`{"error": "..."}`) في `ToolMessage` ليقرأها الـ `LLM` ويصحح الاستعلام في الدورة التالية.

---

## 2. المعمارية (`LangGraph ReAct Topology`)

```mermaid
flowchart LR
    START((START)) --> AGENT["agent (LLM + System Prompt)"]
    AGENT -->|tools_condition: tool_calls| TOOLS["ToolNode"]
    AGENT -->|tools_condition: final answer| END((END))
    TOOLS -->|Observe: rows or SQL error| AGENT
```

---

## 3. تصميم الوحدات (`Module Blueprint`)

| الملف | المسؤولية |
| :--- | :--- |
| `src/sql_explorer/config.py` | تحميل متغيرات البيئة، إعداد `LangSmith`، وتهيئة `ChatGroq` / `ChatGoogleGenerativeAI`. |
| `src/sql_explorer/db.py` | إنشاء قاعدة البيانات التجريبية `ecommerce.db` + دالة التحقق `validate_readonly_sql` + دالة التنفيذ الآمن `execute_readonly_query`. |
| `src/sql_explorer/tools.py` | تغليف 3 أدوات لـ `LangGraph`: `list_tables()`، `describe_table(table_name)`، `run_readonly_sql(query)` مع `Type Hints` و`Docstrings` دقيقة. |
| `src/sql_explorer/agent.py` | تعريف `AgentState`، ربط الأدوات `bind_tools`، وتجميع `StateGraph` بنمط `ReAct`. |
| `src/sql_explorer/cli.py` | واجهة سطر أوامر تدعم `--query` لسؤال واحد أو الوضع التفاعلي، مع `--db` لتمرير أي قاعدة `SQLite` أخرى. |
| `tests/` | اختبارات `pytest` (`test_db.py`, `test_tools.py`) للتحقق من حظر أوامر التعديل، عمل `SELECT`، واكتشاف الجداول والتصحيح الذاتي. |

---

## 4. خطة العمل خطوة بخطوة (نكتبها ونشغلها معاً)

1. **الخطوة 1 — تهيئة المشروع والمستودع:** إنشاء `.gitignore`، `.env.example`، و`requirements.txt`.
2. **الخطوة 2 — طبقة البيانات والأمان (`src/db.py`):** كتابة مولد `ecommerce.db`، ودوال `validate_readonly_sql` و`execute_readonly_query`، ثم تجربتها مباشرة.
3. **الخطوة 3 — أدوات الوكيل (`src/tools.py`):** بناء `list_tables` و`describe_table` و`run_readonly_sql` واختبارها مع `pytest`.
4. **الخطوة 4 — نواة الـ `ReAct Agent` (`src/agent.py` + `src/cli.py`):** بناء `StateGraph`، كتابة الـ `System Prompt`، وتشغيل استعلامات حية عبر `CLI` ومراقبتها في `LangSmith`.
5. **الخطوة 5 — التوثيق النهائي والرفع إلى `GitHub`:** إكمال `README.md`، تهيئة `git init`، ورفع المستودع إلى `GitHub`.

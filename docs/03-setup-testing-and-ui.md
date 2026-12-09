# الإعدادات، الواجهات، والاختبارات (`Config, UI & Testing`)

## 1. الإعدادات عبر `Pydantic BaseSettings`

في [config.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/sql-data-explorer-agent/agent/utils/config.py):
- يقرأ كلاس `Settings` متغيرات البيئة من `.env` تلقائياً مع تجاهل المتغيرات الزائدة (`extra="ignore"`).
- يحمي مفاتيح `groq_api_key` و`google_api_key` و`langsmith_api_key` باستخدام `SecretStr` لمنع تسربها في الـ `logs`.
- يتحقق من الحدود الرقمية (`max_sql_rows` بين `1` و`500`، و`default_recursion_limit` بين `4` و`100`).
- يستخدم `@lru_cache(maxsize=1)` في `get_settings()` ويفعّل `LangSmith` عند ضبط `LANGSMITH_TRACING=true`.
- يهيئ `get_llm()` نموذج `ChatGroq` (`openai/gpt-oss-120b` افتراضياً) مع `ChatGoogleGenerativeAI` كـ `Fallback` بدرجة حرارة `0`.

---

## 2. واجهات التشغيل (`apps/`)

### أ. واجهة سطر الأوامر (`apps/cli.py`)
- سؤال واحد: `python apps/cli.py --query "..."`
- وضع تفاعلي: `python apps/cli.py`
- استهداف قاعدة بيانات مخصصة: `python apps/cli.py --db path/to/db.sqlite`

### ب. واجهة الويب (`apps/streamlit_app.py`)
- **شريط المؤشرات (`KPI Cards`):** اسم القاعدة، عدد الجداول، إجمالي الصفوف، والنموذج النشط.
- **تبويب `Ask & Explore`:** يركز على الاستفسار الحالي (مع إتاحة الاستفسارات السابقة خلف `Show Previous Queries`)، يعرض خطوات `Agent Reasoning & SQL Trace`، يرسم `bar_chart` تلقائياً، ويوفر تحميل النتائج كـ `CSV`، ويعالج `GraphRecursionError` برسالة واضحة.
- **تبويب `Schema & SQL Playground`:** يستعرض الجداول وأول `20` صفاً، ويوفر محرر `SQL` يدوي محمي بنفس دروع القراءة فقط.

---

## 3. الاختبارات (`tests/` — `14/14` اختبارات ناجحة)

| الملف | عدد الاختبارات | ماذا يختبر؟ |
| :--- | :---: | :--- |
| `tests/test_config.py` | `2` | إخفاء `SecretStr` والتحقق من حدود `Settings` |
| `tests/test_db.py` | `9` | حظر أوامر التعديل والحقن (`DROP`, `DELETE`, `INSERT`, `PRAGMA`, `;`) + نجاح `SELECT` |
| `tests/test_schemas.py` | `2` | قيود `min_length` في `DescribeTableInput` و`RunSqlInput` + `SqlQueryResult` |
| `tests/test_tools.py` | `1` | دورة اكتشاف المخطط وإرجاع أخطاء مهيكلة للتصحيح الذاتي |

لتشغيل الاختبارات:
```powershell
pytest -v
```

# توثيق مشروع SQL Data Explorer Agent

دليل هندسي ومعماري شامل يشرح تصميم المشروع، طبقات الحماية، عقود البيانات، والاختبارات.

## فهرس الوثائق

| الملف | المحتوى |
| :--- | :--- |
| [01-architecture.md](./01-architecture.md) | المعمارية الكاملة، تدفق `ReAct`، وتقسيم الطبقات (`agent/`, `apps/`, `tests/`) |
| [02-tools-and-safety.md](./02-tools-and-safety.md) | آلية عمل الأدوات، عقود `Pydantic`، دروع القراءة فقط، والتصحيح الذاتي |
| [03-setup-testing-and-ui.md](./03-setup-testing-and-ui.md) | إعدادات `Pydantic BaseSettings`، واجهات `CLI` و`Streamlit`، واختبارات `pytest` |

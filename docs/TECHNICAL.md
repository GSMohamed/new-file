# Data Decision Engine V2 — التوثيق التقني

## نظرة عامة على الوحدات

| الوحدة | المسؤولية |
|--------|-----------|
| **app.py** | نقطة الدخول، إعداد الصفحات، الشريط الجانبي، توجيه حسب الصلاحيات. |
| **auth** | تسجيل الدخول، الجلسات، الأدوار (manager, analyst, employee, student, tech_engineer)، الصلاحيات. |
| **config** | قراءة الحدود والإعدادات من متغيرات البيئة (DDE_*). |
| **errors** | رسائل أخطاء موحدة للمستخدم، تسجيل الأخطاء، التحقق من SQL والرابط. |
| **i18n** | الترجمة (ar, en, fr, zh) والدالة `t(key, lang, **kwargs)`. |
| **cleaner** | pipeline التنظيف (استبدال ناقص، شذوذ، توحيد، سجل قرارات). |
| **semantic** | تحليل دلالي للأعمدة، قاعدة المعرفة، تنسيق القيم. |
| **intelligence** | بصمة الملف، توليد الرؤى، مقاييس الجودة. |
| **dashboard** | لوحات حسب الشخصية، وضع يدوي/ذكي. |
| **forecasting** | تحميل كسول؛ تنبؤات من البيانات النظيفة. |
| **projects** | إدارة مشاريع المستخدم، تصدير/استيراد JSON. |
| **connectors** | Google Drive، SQL Server، ويب، PDF. |
| **governance** | درجة جودة البيانات، الشارات. |
| **rule_architect** | قواعد ذهبية، اقتراحات، حل تعارضات. |
| **training_lab** | تدريب خلفي، إشراف على الأنماط. |
| **chatbot** | مساعد دردشة للبيانات (Floating AI Nexus). |

## التدفق الرئيسي

1. **الدخول**: `init_auth_state()` ثم التحقق بـ `is_authenticated()`.
2. **مصدر البيانات**: رفع ملف أو Drive أو SQL أو ويب أو PDF → تحقق حجم/صفوف/أعمدة → `raw_data` في الجلسة.
3. **مختبر البيانات**: تشغيل `run_pipeline_cached(raw_data, ...)` → `cleaned_data`، `cleaning_logs`، موافقة ثم تصدير.
4. **الطبقة الدلالية**: `run_semantic_analysis_cached(df, fingerprint)` → داشبورد ومقاييس.
5. **لوحة التحكم**: حسب الدور مع `architect.generate_strategy` و `dash_engine.render_*`.
6. **التنبؤ**: تحميل `ForecastingEngine` عند فتح الصفحة فقط.

## التشغيل والاختبارات

```bash
# تشغيل التطبيق
python -m streamlit run app.py

# تشغيل الاختبارات
pytest tests/ -v
```

## الحدود (من config)

- **DDE_MAX_FILE_MB**: أقصى حجم ملف ميجابايت.
- **DDE_MAX_ROWS**: أقصى عدد صفوف في DataFrame.
- **DDE_MAX_COLUMNS**: أقصى عدد أعمدة.

يتم التحقق منها عند الرفع وعند "المعالجة العامة" لـ `raw_df`.

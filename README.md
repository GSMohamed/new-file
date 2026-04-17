# Data Decision Engine V2

منصة ذكاء أعمال ذاتية — **أقل تدخل + أقصى فهم = بيانات موثوقة**

Autonomous Business Intelligence Platform: data ingestion, cleaning, semantic layer, dashboards, forecasting, and role-based access.

---

## المتطلبات | Requirements

- **Python 3.10+**
- **pip**

---

## التثبيت السريع | Quick Start

### 1) استنساخ / فتح المشروع ثم:

```bash
cd "d:\Data Recovery\Google Anti gravity\new file"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2) إعداد المفتاح (للذكاء الاصطناعي)

انسخ الملف النموذجي وضبط المفتاح:

```bash
copy .env.example .env
```

افتح `.env` وضع مفتاح API (مثلاً Perplexity/OpenAI):

```
DDE_API_KEY=your_api_key_here
```

### 3) تشغيل التطبيق

```bash
python -m streamlit run app.py
```

افتح المتصفح على: **http://localhost:8501**

---

## التشغيل باستخدام Docker

```bash
docker build -t dde-v2 .
docker run -p 8501:8501 -e DDE_API_KEY=your_key_here dde-v2
```

أو مع ملف بيئة:

```bash
docker run -p 8501:8501 --env-file .env dde-v2
```

---

## متغيرات البيئة | Environment Variables

| المتغير | الوصف | الافتراضي |
|--------|--------|-----------|
| `DDE_API_KEY` | مفتاح AI (Perplexity/OpenAI/Gemini) | — |
| `DDE_MAX_FILE_MB` | أقصى حجم ملف ميجابايت | 500 |
| `DDE_MAX_ROWS` | أقصى عدد صفوف في مجموعة البيانات | 2,000,000 |
| `DDE_MAX_COLUMNS` | أقصى عدد أعمدة | 500 |
| `DDE_DB_PATH` | مسار قاعدة البيانات (اختياري) | `data/platform.db` |

---

## هيكل المشروع | Project Structure

```
├── app.py                 # نقطة الدخول الرئيسية
├── modules/
│   ├── auth.py            # تسجيل الدخول والصلاحيات
│   ├── config.py          # إعدادات من متغيرات البيئة
│   ├── errors.py          # معالجة أخطاء موحدة
│   ├── i18n.py            # ترجمة (ar, en, fr, zh)
│   ├── cleaner.py         # pipeline التنظيف
│   ├── dashboard.py       # لوحات التحكم
│   ├── forecasting.py     # التنبؤ
│   └── ...
├── data/                  # قواعد البيانات والمشاريع
├── assets/style.css       # تنسيقات إضافية
├── .env.example           # نموذج متغيرات البيئة
├── Dockerfile
└── requirements.txt
```

---

## الميزات الرئيسية

- **مختبر البيانات**: رفع ملف / Google Drive / SQL Server / ويب / PDF — تنظيف تلقائي وسجل قرارات.
- **الطبقة الدلالية**: فهم الأعمدة، داشبورد عالمي، مقاييس مخصصة.
- **لوحات التحكم**: حسب الشخصية (Manager / Analyst / Employee).
- **التنبؤ**: تنبؤات من البيانات النظيفة.
- **مركز التحكم**: قواعد ذهبية، تدريب، بصمات ملفات (للمهندس التقني).
- **متعدد اللغات**: عربي، إنجليزي، فرنسي، صيني.
- **أمان**: أدوار وصلاحيات، تحقق من المدخلات، حدود حجم.

---

## سجل التدقيق (Audit Log)

الأحداث المهمة (تسجيل الدخول، تشغيل الـ pipeline، حفظ المشروع) تُسجَّل في `data/audit.jsonl` لكل سطر بصيغة JSON. لا تضمّن التفاصيل بيانات حساسة.

## ميزات مستقبلية (اختيارية)

- **استعادة كلمة المرور**: إرسال رابط إعادة تعيين عبر البريد (يتطلب إعداد SMTP أو خدمة بريد).
- **إشعارات داخل التطبيق**: عرض تنبيهات عند انتهاء التدريب أو فشل مصدر البيانات.

## الترخيص والاستخدام

للاستخدام الداخلي والتطوير. تأكد من عدم رفع ملف `.env` أو مفاتيح API إلى أي مستودع.

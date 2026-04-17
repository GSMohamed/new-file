# 🚀 Data Decision Engine V2 — Platform Documentation
### منصة ذكاء الأعمال المستقلة (Autonomous Business Intelligence Platform)
**الفلسفة:** أقل تدخل بشري + أقصى فهم للبيانات = بيانات موثوقة

---

## 📌 نظرة عامة

المنصة مبنية من **2,900+ سطر كود** في الملف الأساسي `app.py`، وبتعتمد على **122 موديول** في مجلد `modules/`. المنصة بتدعم **العربية والإنجليزية** بالكامل، ومصممة تشتغل كـ **Streamlit Web App** مع Dark Mode ثابت وتصميم Premium.

| البند | التفاصيل |
|------|---------|
| **عدد الموديولات** | 122+ ملف Python |
| **حجم التطبيق** | `app.py` = 144 KB (2,903 سطر) |
| **اللغات** | عربي 🇸🇦 + إنجليزي 🇺🇸 |
| **الـ AI** | Gemini 2.0 Flash عبر OpenAI-compatible API |
| **قاعدة البيانات** | DuckDB (في الذاكرة) |
| **الإطار** | Streamlit مع CSS مخصص |
| **المصادقة** | RBAC + SSO (JWT/OIDC) + 2FA |
| **التعلم الآلي** | scikit-learn + PyTorch (CPU) |

---

## 🔐 نظام المصادقة والأمان (Authentication & Security)

### ماذا يحدث عند فتح التطبيق؟

1. **صفحة تسجيل الدخول** — تظهر فوراً إذا المستخدم مش مسجل. فيها:
   - تسجيل دخول بالإيميل وكلمة المرور
   - تسجيل دخول عبر **SSO (Enterprise Single Sign-On)** — يدعم JWT/OIDC tokens
   - **حماية من brute-force**: لو فشلت محاولات كتير، الحساب بيتقفل مؤقتاً
   - **Audit Log**: كل عملية تسجيل دخول (نجاح/فشل) بتتسجل

2. **نظام الأدوار (RBAC)**:
   - كل مستخدم ليه **Role** (analyst, tech_engineer, admin, إلخ)
   - كل Role ليه **صفحات مسموحة** (allowed_pages) و**صلاحيات** (features)
   - بعض الصفحات زي Command Center بتظهر فقط لـ tech_engineer

3. **مكونات الأمان**:

| الملف | الوظيفة |
|------|---------|
| `auth.py` (33KB) | تسجيل الدخول، SSO، RBAC، SCIM provisioning، حماية brute-force |
| `two_factor_auth.py` | مصادقة ثنائية TOTP |
| `row_level_security.py` | أمان على مستوى الصفوف — كل مستخدم يشوف بياناته بس |
| `privacy.py` | كشف وإخفاء البيانات الحساسة (PII masking) |
| `security.py` | أدوات أمان عامة |
| `audit_log.py` | تسجيل كل العمليات |

---

## 📊 الشريط الجانبي (Sidebar) — مركز التحكم

الشريط الجانبي فيه أدوات مهمة بتظهر **دائماً**:

### 1. اختيار اللغة
- بين العربية والإنجليزية
- لما تختار عربي، الواجهة بتتحول RTL (من اليمين لليسار)

### 2. Quick Onboarding (10 دقائق)
- خطوات إرشادية للمستخدمين الجدد
- شريط تقدم (Progress Bar)
- زر **Smart Setup** — يشغّل كل الخطوات تلقائياً
- زر **Go to Insights** — يودّيك مباشرة لصفحة التقارير

### 3. مزامنة البيانات (Sync Data)
- زر **Sync Data Now** — يسحب آخر بيانات من المصدر ويعيد بناء الـ Pipeline
- المصادر المدعومة للمزامنة التلقائية: **Google Drive, SQL Server, Web URL**
- **جدولة تلقائية**: اختار الفترة (5 دقائق لـ 4 ساعات) + تنبيهات تلقائية
- تنبيه لو عدد الصفوف تغير بنسبة كبيرة أو نسبة الـ Null زادت

### 4. Performance Hub
- يظهر **حجم البيانات** وحالة الأداء
- لو البيانات كبيرة (Large tier)، بيعرض زر لبناء **Optimized Extract** في الخلفية
- البيانات الكبيرة بتتعامل بـ **pre-aggregation** عشان السرعة

### 5. إدارة المشاريع (Projects)
- إنشاء مشاريع جديدة أو تحميل مشاريع سابقة
- كل مشروع بيحتفظ بالبيانات والإعدادات

### 6. معلومات المستخدم + تسجيل الخروج

---

## 🗺️ الصفحات الرئيسية (6 صفحات)

المنصة فيها **6 صفحات رئيسية** حسب صلاحيات المستخدم:

---

### 📄 الصفحة 1: Data Lab (معمل البيانات)
**المفتاح:** `data_lab` | **الكابشن:** تنظيف وتحضير البيانات

#### ماذا يحدث هنا؟

**1. رفع البيانات:**
- رفع ملفات CSV, Excel, JSON
- اتصال بـ Google Drive, SQL Server, Web URL (Scraper)
- **Industry Templates**: قوالب جاهزة (Retail, Healthcare, Finance, etc.) — تولّد بيانات تجريبية

**2. خط أنابيب التنظيف (Cleaning Pipeline):**
- الموديول: `cleaner.py` (33KB — أكبر موديول تنظيف)
- يشتغل تلقائياً اول ما ترفع بيانات:
  - كشف وتحويل أنواع الأعمدة (تاريخ، رقم، نص)
  - إزالة الأعمدة المكررة والفارغة
  - معالجة القيم الناقصة (Imputation) — 9 استراتيجيات
  - كشف وعلاج القيم الشاذة (Outliers)
  - توحيد النصوص (Harmonization)
  - **3 أوضاع**: Basic, Advanced, Smart

**3. الاستراتيجيات المتاحة للـ Imputation:**

| الطريقة | الملف | كيف تشتغل |
|---------|------|-----------|
| Mean/Median | `hyper_impute.py` | المتوسط للأرقام، المنوال للنصوص |
| KNN | `hyper_impute.py` | أقرب K جيران (scikit-learn) |
| Iterative (MICE) | `hyper_impute.py` | تكراري متعدد المتغيرات |
| Random Forest | `hyper_impute.py` | شجرة عشوائية لكل عمود |
| **VAE (Deep Generative)** | `hyper_impute.py` | شبكة عصبية توليدية بـ numpy ⭐ |
| **MISGAN** | `hyper_impute.py` | GAN حقيقي بـ PyTorch (WGAN-GP) ⭐ |
| Interpolation | `hyper_impute.py` | استكمال خطي للسلاسل الزمنية |
| Forward Fill | `hyper_impute.py` | حمل آخر قيمة للأمام |
| Smart Auto | `hyper_impute.py` | اختيار أفضل طريقة لكل عمود تلقائياً |

**4. نتائج التنظيف:**
- **ملخص بصري**: قبل/بعد (عدد القيم الناقصة، النسب المئوية)
- **Strategy Memo**: ملاحظات الذكاء الاصطناعي عن جودة البيانات
- **تحميل البيانات المنظفة**: CSV

---

### 📄 الصفحة 2: Logic Engine (محرك المنطق)
**المفتاح:** `logic_engine` | **الكابشن:** التحليل الدلالي

#### ماذا يحدث هنا؟

| الموديول | الوظيفة |
|---------|---------|
| `semantic.py` (32KB) | **الطبقة الدلالية** — يحلل أنواع الأعمدة (KPI, Dimension, Date, ID) ويكتشف العلاقات بينهم تلقائياً |
| `correlation_engine.py` | حساب **الارتباطات** بين كل الأعمدة الرقمية (Pearson, Spearman) |
| `intelligence.py` | **محرك الرؤى** — يولّد insights تلقائية (اتجاهات، شذوذ، أنماط) |
| `rule_architect.py` | بناء **قواعد عمل** (Business Rules) تلقائياً من البيانات |
| `domain_detector.py` | كشف **نوع المجال** (Retail, Finance, Healthcare) من أسماء الأعمدة |
| `relationship_discovery.py` | اكتشاف العلاقات بين الجداول |
| `logic_auditor.py` | تدقيق **المنطق التجاري** — يكتشف تناقضات في البيانات |

**ماذا يحدث عملياً:**
1. يحلل كل عمود ويصنفه (KPI / Dimension / Date / ID)
2. يحسب الارتباطات بين الأعمدة الرقمية
3. يكتشف القواعد التلقائية (مثلاً: "Sales = Price × Quantity")
4. يولّد رؤى ذكية عن الأنماط والاتجاهات
5. يكشف نوع المجال (Retail, HR, Finance)

---

### 📄 الصفحة 3: Insights Hub (مركز الرؤى)
**المفتاح:** `insights_hub` | **الكابشن:** لوحة المعلومات والتصور

#### ماذا يحدث هنا؟

هذه أقوى صفحة وفيها **Dashboard تلقائي بالكامل**:

| الموديول | الوظيفة |
|---------|---------|
| `dashboard.py` (53KB ⭐) | **محرك اللوحات** — أكبر موديول في المنصة. يولّد KPI cards, charts, tables تلقائياً |
| `auto_dashboard.py` | لوحة معلومات **بنقرة واحدة** — يختار أفضل الرسوم البيانية تلقائياً |
| `chart_advisor.py` | مستشار الرسوم البيانية — يقترح نوع الـ Chart المناسب |
| `advanced_viz.py` (25KB) | مكتبة تصور متقدمة (Heatmaps, Treemaps, Sankey, Radar, إلخ) |
| `viz_recommender.py` | يحلل البيانات ويقترح أفضل تصورات |
| `interactive_explorer.py` | مستكشف تفاعلي (Drag & Drop) |
| `comparison.py` | مقارنة بين مجموعات بيانات |

**العمليات:**
1. **KPI Cards**: يكتشف تلقائياً الأرقام المهمة (مبيعات، أرباح, عدد عملاء) ويعرضها كبطاقات
2. **الرسوم البيانية التلقائية**: Plotly charts بتتولد حسب نوع البيانات
3. **التحليلات التفاعلية**: فلاتر + تصفية + تنقل في البيانات
4. **PDF Export**: تصدير اللوحة كملف PDF مع `pdf_export.py`
5. **Executive Briefing**: ملخص تنفيذي مخصص للإدارة مع `executive_briefing.py`

---

### 📄 الصفحة 4: Forecasting (التنبؤ)
**المفتاح:** `forecasting` | **الكابشن:** التنبؤ الزمني

#### ماذا يحدث هنا؟

| الموديول | الوظيفة |
|---------|---------|
| `forecasting.py` | تنبؤات أساسية (Moving Average, Linear) |
| `advanced_forecasting.py` | Prophet + ARIMA + STL decomposition |
| `timeseries_pro.py` (35KB ⭐) | **محرك السلاسل الزمنية المتقدم** — 8 طرق تنبؤ |

**طرق التنبؤ المتاحة (Time Series Pro):**

| الطريقة | التقنية | الوصف |
|---------|---------|-------|
| Linear | Linear Regression (scikit-learn) | خط مستقيم بسيط |
| Polynomial | Polynomial Features (scikit-learn) | منحنى متعدد الحدود |
| Moving Average | Rolling Mean (numpy) | متوسط متحرك |
| Exp Smoothing | Exponential Smoothing (statsmodels) | تنعيم أسي |
| Holt-Winters | Triple Exponential (statsmodels) | موسمية + اتجاه |
| **Codebook (ReCast)** | K-Means على sliding windows ⭐ | يكتشف أنماط متكررة ويكررها |
| **TiRex (xLSTM)** | Foundation Model 35M params ⭐ | موديل حقيقي من HuggingFace — zero-shot |
| **Ensemble** | متوسط كل الطرق | يجمع كل التنبؤات ويأخذ متوسطها |

**كيف يشتغل TiRex؟**
1. المستخدم يختار عمود التاريخ + عمود القيمة + فترة التنبؤ
2. الموديل بينزل من HuggingFace (`NX-AI/TiRex`) — مرة واحدة (يتخزن في الكاش)
3. البيانات بتتحول لـ PyTorch tensor
4. الموديل بيتنبأ بـ quantiles (نسب مئوية) — بنستخدم الـ 10% و90% كفترة ثقة
5. النتيجة بتتعرض كرسم بياني مع خطوط الثقة

---

### 📄 الصفحة 5: Research Lab (معمل الأبحاث)
**المفتاح:** `research_lab` | **الكابشن:** أدوات بحثية متقدمة

هذي أكبر صفحة — فيها **18 تاب (Tab)** من أدوات الأبحاث المتقدمة:

#### Research Lab Tabs — المجموعة الأساسية:

| التاب | الموديول | ماذا يفعل |
|------|---------|-----------|
| **NL2SQL** | `nl2sql_engine.py` (34KB) | اكتب سؤال بالعربي أو الإنجليزي → يحوله لـ SQL → ينفّذه → يعرض النتيجة + Chart اقترجي |
| **TabPFN** | `tabpfn_engine.py` | تصنيف البيانات الجدولية بـ Prior-Fitted Networks — موديل بدون تدريب |
| **Causal Engine** | `causal_engine.py` | تحليل **السببية** (Causal Inference) — يكتشف ايه بيأثر على ايه |
| **Mamba Anomaly** | `mamba_anomaly.py` | كشف الشذوذ بـ **State-Space Models** (Mamba architecture) |
| **RL Cleaner** | `rl_cleaner.py` | تنظيف ذكي بـ **Reinforcement Learning** — يتعلم أفضل طريقة تنظيف |
| **Data Storytelling** | `data_storytelling.py` (31KB) | يكتب **قصة** عن البيانات — تقرير سردي بالعربي/الإنجليزي |
| **Explainability** | `explainability.py` (30KB) | تفسير نتائج الموديلات (SHAP/LIME) — "ليه الموديل أخد القرار ده؟" |

#### Research Lab Tabs — المرحلة 1 (Discovery):

| التاب | الموديول | ماذا يفعل |
|------|---------|-----------|
| **Auto EDA** | `auto_eda.py` | تحليل استكشافي **تلقائي بالكامل** — إحصائيات + توزيعات + ارتباطات |
| **Advanced Anomaly** | `advanced_anomaly.py` | كشف شذوذ بـ **عدة خوارزميات** (Isolation Forest, LOF, Z-Score, IQR) |
| **Data Validation** | `data_validation_engine.py` | فحص **جودة البيانات** — قواعد + constraints + schema validation |
| **Viz Recommender** | `viz_recommender.py` | يحلل بياناتك ويقترح **أفضل رسوم** بيانية |
| **Feature Engine** | `feature_engine.py` | هندسة الميزات **تلقائياً** — يولّد أعمدة جديدة مفيدة |

#### Research Lab Tabs — المرحلة 2 (ML):

| التاب | الموديول | ماذا يفعل |
|------|---------|-----------|
| **AutoML Arena** | `advanced_automl.py` | يدرّب ويقارن **عدة موديلات ML** تلقائياً ويختار الأفضل |
| **HyperImpute** | `hyper_impute.py` (30KB) | 9 طرق لملء البيانات الناقصة — بما فيهم **VAE** و**MISGAN** ⭐ |
| **Synthetic Data** | `synthetic_data_engine.py` | يولّد **بيانات صناعية** تشبه البيانات الحقيقية |

#### Research Lab Tabs — المرحلة 3 (Advanced):

| التاب | الموديول | ماذا يفعل |
|------|---------|-----------|
| **Time Series Pro** | `timeseries_pro.py` (35KB) | 8 طرق تنبؤ متقدمة بما فيهم **TiRex** و**Codebook** ⭐ |
| **Graph Analytics** | `graph_analytics.py` | تحليل **الشبكات والرسوم البيانية** — اكتشاف clusters وعلاقات |
| **Report Generator** | `report_generator.py` | مولّد تقارير **تلقائي** — PDF/HTML |

---

### 📄 الصفحة 6: Command Center (مركز القيادة)
**المفتاح:** `command_center` | **الكابشن:** إدارة ومراقبة النظام
**ملاحظة:** هذه الصفحة تظهر فقط لـ **tech_engineer**

#### ماذا يحدث هنا؟

| الموديول | الوظيفة |
|---------|---------|
| `operations_dashboard.py` | لوحة مراقبة النظام — Jobs, Queues, Health |
| `monitoring.py` | مقاييس النظام (CPU, Memory, Disk) |
| `advanced_alerts.py` | نظام تنبيهات ذكي |
| `cost_management.py` | إدارة التكاليف والموارد |
| `cost_optimizer.py` | تحسين التكاليف |
| `go_live_readiness.py` | تقييم جاهزية الإطلاق |
| `data_governance.py` | سياسات حوكمة البيانات |
| `data_observability.py` | مراقبة جودة البيانات في الوقت الحقيقي |

---

## 🤖 الذكاء الاصطناعي (AI System)

### كيف يشتغل الـ AI في المنصة؟

**الملف الأساسي:** `ai_config.py` — Singleton class يدير كل اتصالات الـ AI

```
┌─────────────────────────┐
│     AIConfig (Singleton) │
│  ┌────────────────────┐  │
│  │  OpenAI API Client │  │  ← يتكلم مع Gemini عبر OpenAI-compatible endpoint
│  │  Model: gemini-2.0 │  │
│  │  flash-001         │  │
│  └────────────────────┘  │
│  ┌────────────────────┐  │
│  │  Perplexity Client │  │  ← بحث ذكي (اختياري)
│  └────────────────────┘  │
└─────────────────────────┘
```

### الموديولات اللي بتستخدم AI:

| الموديول | استخدام الـ AI |
|---------|--------------|
| `nl2sql_engine.py` | يحوّل أسئلة طبيعية لـ SQL عبر **Gemini** مع CodeS-style prompting |
| `intelligence.py` | يولّد **رؤى** عن البيانات تلقائياً |
| `consultant.py` | مستشار أعمال AI — يقدم نصائح استراتيجية |
| `chatbot.py` | شات بوت يجاوب على أسئلة عن البيانات |
| `conversational_ai.py` | محادثة طبيعية مع البيانات |
| `local_ai_agent.py` | وكيل AI محلي يشتغل بدون إنترنت |
| `ai_copilot.py` (26KB) | مساعد AI شامل — يطلع في كل الصفحات كـ Floating button |
| `data_storytelling.py` | يكتب قصص عن البيانات بالـ AI |
| `executive_briefing.py` | ملخصات تنفيذية بالـ AI |

### الـ AI Nexus (المساعد العائم):
- زر عائم بيظهر في **كل صفحة** (`render_floating_ai_nexus`)
- بضغطة واحدة تفتح **Chatbot** يجاوبك عن بياناتك
- بيستخدم `DataChatbot` من `chatbot.py`

---

## 🔌 مصادر البيانات (Data Connectors)

| المصدر | الموديول | كيف يشتغل |
|--------|---------|-----------|
| **ملف محلي** | `app.py` | رفع CSV/Excel/JSON مباشرة |
| **Google Drive** | `connectors.py` | لينك Google Drive → تحميل + parse |
| **SQL Server** | `connectors.py` | اتصال مباشر بقاعدة بيانات |
| **Web Scraping** | `connectors.py` | سحب بيانات من صفحة ويب |
| **Cloud APIs** | `advanced_connectors.py` | اتصال بـ AWS, GCP, Azure |
| **BigData** | `bigdata.py` | معالجة بيانات ضخمة |
| **Streaming** | `streaming.py` | بيانات في الوقت الحقيقي |
| **PDF/Documents** | `document_processor.py` | استخراج بيانات من PDF و Documents |

---

## 🏢 ميزات المؤسسات (Enterprise Features)

| الميزة | الموديول | الوصف |
|--------|---------|------|
| **Workflow Engine** | `workflow_engine.py` | أتمتة العمليات — سلاسل خطوات |
| **Workflow Orchestration** | `workflow_orchestration.py` | تنظيم سلاسل العمل المعقدة |
| **Collaboration** | `collaboration.py` | تعاون الفريق — تعليقات + مشاركة |
| **Multi-Tenant** | `multi_tenant.py` | دعم عدة مؤسسات على نفس المنصة |
| **Version Control** | `version_control.py` | تتبع إصدارات البيانات |
| **Data Lineage** | `lineage.py` | تتبع مصدر كل قطعة بيانات |
| **Data Mesh** | `data_mesh.py` | معمارية Data Mesh |
| **Knowledge Graph** | `knowledge_graph.py` (26KB) | رسم بياني للمعرفة — علاقات الكيانات |
| **Feature Store** | `feature_store.py` | تخزين وإدارة الميزات |
| **Notebook** | `notebook_integration.py` | تكامل مع Jupyter Notebooks |
| **Plugin Manager** | `plugin_manager.py` | نظام إضافات مفتوح |
| **API Playground** | `api_playground.py` | اختبار API REST |
| **Backup** | `backup.py` | نسخ احتياطي |

---

## 📈 نظام التعلم والتوصيات

| الميزة | الموديول | الوصف |
|--------|---------|------|
| **Learning Lab** | `learning.py` | وضع تعليمي — يشرح كل خطوة |
| **Adaptive Learning** | `adaptive_learning.py` (27KB) | تعلّم متكيّف مع مستوى المستخدم |
| **Training Lab** | `training_lab.py` | تدريب تفاعلي على ML |
| **Recommendations** | `recommendations.py` (21KB) | توصيات ذكية بناء على البيانات |
| **Smart Suggestions** | `smart_suggestions.py` | اقتراحات سياقية — "الخطوة التالية الأفضل" |
| **Performance Learning** | `performance_learning.py` | تحسين أداء ML تدريجياً |

---

## 🌐 نظام الترجمة (i18n)

**الملف:** `i18n.py` (54KB — أكبر ملف في المنصة!)

- كل نص في المنصة مخزّن كـ **key** (مثل `app_title`, `page_pipeline`)
- الدالة `t(key, lang)` بترجع الترجمة المناسبة
- بدعم **العربية** و**الإنجليزية** بالكامل
- لما اللغة عربية، الـ CSS بيتحول لـ **RTL** (من اليمين لليسار)

---

## ⚡ نظام الأداء والتخزين المؤقت

| الملف | الوظيفة |
|------|---------|
| `cache.py` | نظام كاش مركزي (TTL 1 ساعة) |
| `performance_hub.py` | تصنيف البيانات (small/medium/large) + pre-aggregation |
| `background_jobs.py` | مهام في الخلفية (ThreadPoolExecutor) |
| `storage.py` | تخزين محلي |
| `database.py` | اتصالات قاعدة البيانات |

**كيف يشتغل:**
1. لما ترفع بيانات، النظام يصنفها حسب الحجم (small < 10K, medium < 100K, large > 100K)
2. البيانات الكبيرة تتعامل بـ **pre-aggregated extract** في الخلفية
3. النتائج بتتخزن في الكاش (TTL 1 ساعة) لتجنب إعادة الحساب
4. الـ Cleaning Pipeline نفسه **cached** — لو البيانات ما اتغيرتش، مش هيتنفذ تاني

---

## ⭐ آخر التطويرات (Latest Updates)

### 🔬 Integration 1: TiRex — موديل xLSTM لتنبؤ السلاسل الزمنية
- **المصدر:** ورقة بحثية TiRex + مستودع `tirex-main.zip`
- **الموديل:** `NX-AI/TiRex` من HuggingFace — **35 مليون parameter**
- **المعمارية:** sLSTM (extended Long Short-Term Memory)
- **الإضافة:** ميثود `_tirex_forecast()` في `timeseries_pro.py`
- **كيف يشتغل:**
  1. يحمّل الموديل من HuggingFace (مرة واحدة — يتخزن بـ `@st.cache_resource`)
  2. يحوّل البيانات لـ PyTorch tensor
  3. يستدعي `model.forecast(context, prediction_length)` — **zero-shot** (بدون تدريب)
  4. يرجّع quantiles (نسب مئوية) — بنستخدمهم كفترات ثقة
- **الاعتماديات:** `torch` (CPU-only, installed at `libs/`) + `tirex` + `huggingface-hub`

### 🔬 Integration 2: MISGAN — GAN لملء البيانات الناقصة
- **المصدر:** ورقة بحثية MISGAN (Li et al.) + مستودع `misgan-master.zip`
- **المعمارية الأصلية:** مصممة للصور (MNIST/CelebA) — **تم تعديلها** للبيانات الجدولية
- **الإضافة:** ميثود `_misgan_impute()` في `hyper_impute.py`
- **كيف يشتغل:**
  1. بيبني 4 شبكات عصبية:
     - **Data Generator**: ينتج بيانات وهمية كاملة من noise
     - **Imputer Network**: يملأ القيم الناقصة (`input * mask + noise * (1-mask)` → FC net → sigmoid)
     - **Data Critic**: Wasserstein critic يقيّم جودة البيانات الوهمية
     - **Imputation Critic**: Wasserstein critic يقيّم جودة الملء
  2. **WGAN-GP Training**: تدريب بـ gradient penalty (λ=10)
  3. **Adversarial + Autoencoding Loss**: خسارة مزدوجة — يحافظ على القيم الموجودة ويتعلم من التوزيع
  4. النتيجة: القيم الناقصة تتملأ بقيم **واقعية** تتبع توزيع البيانات الأصلية
- **الاعتماديات:** `torch` (CPU-only) + `torch.nn` + `torch.optim`

### 🔬 Integration 3: CodeS — تحسين NL2SQL بتقنيات البحث
- **المصدر:** ورقة بحثية CodeS (Text-to-SQL LLM) + مستودع `codes-main.zip`
- **ملاحظة:** الموديل نفسه (15 مليار parameter) **مستحيل يشتغل محلياً** — فاستخدمنا **تقنياته** مع Gemini
- **الإضافات في `nl2sql_engine.py`:**
  1. **Compact Schema Serialization**: `data : "price" (num), "category" (text), "date" (date)` — تنسيق مختصر يفهمه الـ LLM أسرع
  2. **Skeleton Extraction** (`_skeleton_extract()`): يحوّل السؤال لهيكل — "أعلى 5 منتجات في المبيعات" → "أعلى _ _ في _" — يساعد في مطابقة أنماط الاستعلامات
  3. **Schema Filtering** (`_codes_filter_schema()`): بدل ما يبعت **كل** الأعمدة للـ AI، بيحلل السؤال ويبعت **الأعمدة ذات الصلة فقط** — يحسّن الدقة ويقلل التكلفة
  4. **Enhanced Prompt**: الـ system prompt للـ Gemini اتحسّن بـ 3 أقسام جديدة (Compact Schema + Filtered Schema + Skeleton)

### 🔬 تطويرات سابقة:
- **Codebook Forecasting (ReCast)**: K-Means على sliding windows لاكتشاف الأنماط المتكررة
- **VAE Imputation**: شبكة عصبية توليدية خفيفة بـ numpy (بدون PyTorch)
- **CodeS-Inspired Prompting**: Few-shot examples بالعربي والإنجليزي + Arabic→SQL mapping
- **Self-Correction**: لو الـ SQL فشل، الـ AI يحاول يصلحه تلقائياً

---

## 🛠️ Technology Stack

| الطبقة | التقنية |
|-------|---------|
| **Frontend** | Streamlit + CSS مخصص (Dark Mode) |
| **Backend** | Python 3.13 |
| **AI/LLM** | Gemini 2.0 Flash (OpenAI-compatible API) |
| **Database** | DuckDB (في الذاكرة) |
| **ML** | scikit-learn (classification, regression, clustering) |
| **Deep Learning** | PyTorch CPU-only (TiRex + MISGAN) |
| **Visualization** | Plotly, Matplotlib, Seaborn |
| **Time Series** | statsmodels (ARIMA, Holt-Winters, Decomposition) |
| **NLP** | NLTK (اختياري — skeleton extraction) |
| **Auth** | bcrypt + TOTP (2FA) + JWT/OIDC (SSO) |
| **i18n** | نظام ترجمة مخصص (54KB ملف ترجمات) |
| **Caching** | نظام كاش مبني مخصص + Streamlit cache |

---

## 📁 هيكل المشروع

```
new file/
├── app.py                           # التطبيق الرئيسي (2,903 سطر)
├── PLATFORM_SUMMARY.md              # هذا الملف
├── assets/
│   └── style.css                    # تصميم CSS مخصص
├── libs/                            # PyTorch CPU-only (مثبت هنا)
│   └── torch/
└── modules/                         # 122 موديول Python
    ├── ai_config.py                 # إعدادات AI (Gemini/OpenAI)
    ├── auth.py                      # مصادقة + RBAC + SSO
    ├── cleaner.py                   # خط أنابيب التنظيف
    ├── dashboard.py                 # محرك اللوحات (53KB)
    ├── hyper_impute.py              # 9 طرق Imputation + VAE + MISGAN
    ├── nl2sql_engine.py             # NL→SQL (CodeS-enhanced + Gemini)
    ├── timeseries_pro.py            # 8 طرق تنبؤ + TiRex + Codebook
    ├── i18n.py                      # ترجمات عربي/إنجليزي (54KB)
    ├── semantic.py                  # تحليل دلالي (32KB)
    ├── ui.py                        # مكونات واجهة (42KB)
    ├── intelligence.py              # محرك الرؤى
    ├── data_storytelling.py         # قصص البيانات
    ├── explainability.py            # تفسير AI (SHAP/LIME)
    ├── knowledge_graph.py           # رسم بياني للمعرفة
    └── ... (110+ modules more)
```

---

> **مبنية بـ ❤️ — مدعومة بـ Gemini AI + نماذج بحثية حقيقية (TiRex + MISGAN + CodeS)**

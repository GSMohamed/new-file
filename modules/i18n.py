"""
Internationalization (i18n) Module
Supports: Arabic (ar), English (en), French (fr), Chinese (zh)
"""
import re

LANGUAGES = {
    "ar": "Arabic",
    "en": "English",
    "fr": "French",
    "zh": "Chinese"
}

# RTL Languages
RTL_LANGUAGES = ["ar"]

TRANSLATIONS = {
    # ============ APP MAIN ============
    "app_title": {
        "ar": "🚀 محرك قرارات البيانات (V2)",
        "en": "🚀 Data Decision Engine (V2)",
        "fr": "🚀 Moteur de Décision de Données (V2)",
        "zh": "🚀 数据决策引擎 (V2)"
    },
    "role_tech_engineer": {
        "ar": "المهندس التقني",
        "en": "Tech Engineer",
        "fr": "Ingénieur Technique",
        "zh": "技术工程师"
    },
    "app_subtitle": {
        "ar": "أقل تدخل + أقصى فهم = بيانات موثوقة",
        "en": "Minimum Intervention + Maximum Understanding = Trustworthy Data",
        "fr": "Intervention Minimale + Compréhension Maximale = Données Fiables",
        "zh": "最小干预 + 最大理解 = 可信数据"
    },
    
    # ============ SIDEBAR ============
    "control_center": {
        "ar": "مركز التحكم",
        "en": "Control Center",
        "fr": "Centre de Contrôle",
        "zh": "控制中心"
    },
    "navigation": {
        "ar": "التنقل",
        "en": "Navigation",
        "fr": "Navigation",
        "zh": "导航"
    },
    "data_source": {
        "ar": "📁 مصدر البيانات",
        "en": "📁 Data Source",
        "fr": "📁 Source de Données",
        "zh": "📁 数据源"
    },
    "upload_file": {
        "ar": "رفع ملف CSV/Excel",
        "en": "Upload CSV/Excel",
        "fr": "Télécharger CSV/Excel",
        "zh": "上传 CSV/Excel"
    },
    "api_key": {
        "ar": "🔑 مفتاح API للذكاء الاصطناعي",
        "en": "🔑 AI API Key",
        "fr": "🔑 Clé API IA",
        "zh": "🔑 AI API密钥"
    },
    "language": {
        "ar": "🌐 اللغة",
        "en": "🌐 Language",
        "fr": "🌐 Langue",
        "zh": "🌐 语言"
    },
    
    # ============ PAGES ============
    "page_pipeline": {
        "ar": "1. مختبر البيانات ⚗️",
        "en": "1. Data Lab ⚗️",
        "fr": "1. Laboratoire de Données ⚗️",
        "zh": "1. 数据实验室 ⚗️"
    },
    "page_semantic": {
        "ar": "2. محرك المنطق 🧠",
        "en": "2. Logic Engine 🧠",
        "fr": "2. Moteur Logique 🧠",
        "zh": "2. 逻辑引擎 🧠"
    },
    "page_dashboard": {
        "ar": "3. مركز الرؤى 📊",
        "en": "3. Insights Hub 📊",
        "fr": "3. Centre d'Insights 📊",
        "zh": "3. 洞察中心 📊"
    },
    "page_consultant": {
        "ar": "4. الجناح الاستراتيجي 🎯",
        "en": "4. Strategic Suite 🎯",
        "fr": "4. Suite Stratégique 🎯",
        "zh": "4. 战略套件 🎯"
    },
    "page_forecasting": {
        "ar": "4. التنبؤ المستقبلي 🔮",
        "en": "4. Future Forecasting 🔮",
        "fr": "4. Prévision Future 🔮",
        "zh": "4. 未来预测 🔮"
    },
    "page_admin": {
        "ar": "5. غرفة القيادة 🛡️",
        "en": "5. Command Center 🛡️",
        "fr": "5. Centre de Commande 🛡️",
        "zh": "5. 指挥中心 🛡️"
    },
    "page_research": {
        "ar": "6. مختبر الأبحاث 🧬",
        "en": "6. Research Lab 🧬",
        "fr": "6. Laboratoire de Recherche 🧬",
        "zh": "6. 研究实验室 🧬"
    },
    "page_settings": {
        "ar": "الإعدادات ⚙️",
        "en": "Settings ⚙️",
        "fr": "Paramètres ⚙️",
        "zh": "设置 ⚙️"
    },
    
    # ============ PAGE CAPTIONS ============
    "caption_pipeline": {
        "ar": "معالجة وتنقية البيانات",
        "en": "Data Processing & Purification",
        "fr": "Traitement et Purification des Données",
        "zh": "数据处理与净化"
    },
    "caption_semantic": {
        "ar": "التحليل الدلالي والاستدلال",
        "en": "Semantic Analysis & Reasoning",
        "fr": "Analyse Sémantique et Raisonnement",
        "zh": "语义分析与推理"
    },
    "caption_dashboard": {
        "ar": "لوحات القيادة التفاعلية",
        "en": "Interactive Dashboards & Visuals",
        "fr": "Tableaux de Bord Interactifs",
        "zh": "交互式仪表板与可视化"
    },
    "caption_consultant": {
        "ar": "التوصيات والذكاء التنبؤي",
        "en": "AI Recommendations & Forecasting",
        "fr": "Recommandations IA et Prévisions",
        "zh": "AI推荐与预测"
    },
    "caption_forecasting": {
        "ar": "التحليلات التنبؤية والتخطيط",
        "en": "Predictive Analytics & Planning",
        "fr": "Analyse Prédictive et Planification",
        "zh": "预测分析与规划"
    },
    "caption_admin": {
        "ar": "إدارة القواعد والتعلم الآلي",
        "en": "Rules Management & Machine Learning",
        "fr": "Gestion des Règles et Apprentissage",
        "zh": "规则管理与机器学习"
    },
    "caption_research": {
        "ar": "NL2SQL • AutoML • السببية • كشف الشذوذ • التنظيف الذكي",
        "en": "NL2SQL • AutoML • Causal AI • Anomaly Detection • Smart Cleaner",
        "fr": "NL2SQL • AutoML • IA Causale • Détection d'Anomalies • Nettoyeur Intelligent",
        "zh": "NL2SQL • AutoML • 因果AI • 异常检测 • 智能清洗"
    },
    "caption_settings": {
        "ar": "إدارة المفتاح والفحص والإعدادات",
        "en": "Credentials, checks, and platform preferences",
        "fr": "Identifiants, vérifications et préférences",
        "zh": "凭据、检查与平台偏好"
    },
    
    # ============ DATA LAB PAGE ============
    "pipeline_header": {
        "ar": "⚗️ مختبر البيانات | معالجة متسلسلة",
        "en": "⚗️ Data Lab | Sequential Processing",
        "fr": "⚗️ Laboratoire de Données | Traitement Séquentiel",
        "zh": "⚗️ 数据实验室 | 顺序处理"
    },
    "initial_audit": {
        "ar": "🔍 التدقيق الأولي",
        "en": "🔍 Initial Audit",
        "fr": "🔍 Audit Initial",
        "zh": "🔍 初始审计"
    },
    "engine_config": {
        "ar": "⚙️ إعدادات المحرك",
        "en": "⚙️ Engine Configuration",
        "fr": "⚙️ Configuration du Moteur",
        "zh": "⚙️ 引擎配置"
    },
    "rows": {
        "ar": "الصفوف",
        "en": "Rows",
        "fr": "Lignes",
        "zh": "行数"
    },
    "columns": {
        "ar": "الأعمدة",
        "en": "Columns",
        "fr": "Colonnes",
        "zh": "列数"
    },
    "intelligence_mode": {
        "ar": "وضع الذكاء",
        "en": "Intelligence Mode",
        "fr": "Mode Intelligence",
        "zh": "智能模式"
    },
    "mode_standard": {
        "ar": "قياسي (إحصائي)",
        "en": "Standard (Statistical)",
        "fr": "Standard (Statistique)",
        "zh": "标准(统计)"
    },
    "mode_advanced": {
        "ar": "متقدم (مُعزَّز بالذكاء الاصطناعي)",
        "en": "Advanced (AI-Enhanced)",
        "fr": "Avancé (Amélioré par IA)",
        "zh": "高级(AI增强)"
    },
    "imputation_logic": {
        "ar": "منطق تعبئة القيم الناقصة",
        "en": "Imputation Logic",
        "fr": "Logique d'Imputation",
        "zh": "填充逻辑"
    },
    "execute_engine": {
        "ar": "🚀 تشغيل محرك القرارات",
        "en": "🚀 Execute Decision Engine",
        "fr": "🚀 Exécuter le Moteur de Décision",
        "zh": "🚀 执行决策引擎"
    },
    "integrity_failure": {
        "ar": "العملية توقفت: فشل اختبار السلامة",
        "en": "Process stopped: Integrity Failure",
        "fr": "Processus arrêté: Échec d'Intégrité",
        "zh": "进程停止:完整性失败"
    },
    "audit_complete": {
        "ar": "تم إنجاز تدقيق البيانات. تم تطبيق المعيار الذهبي.",
        "en": "The Data Audit is Complete. Gold Standard applied.",
        "fr": "L'Audit des Données est Terminé. Standard Or appliqué.",
        "zh": "数据审计完成。已应用金标准。"
    },
    "data_processed": {
        "ar": "تمت معالجة البيانات بنجاح.",
        "en": "Data Successfully Processed.",
        "fr": "Données Traitées avec Succès.",
        "zh": "数据处理成功。"
    },
    "trust_badge": {
        "ar": "مؤشر الثقة",
        "en": "Trust Badge",
        "fr": "Badge de Confiance",
        "zh": "信任徽章"
    },
    "decision_log": {
        "ar": "📜 سجل القرارات الذكي",
        "en": "📜 Smart Decision Log",
        "fr": "📜 Journal de Décision Intelligent",
        "zh": "📜 智能决策日志"
    },
    "cleaned_preview": {
        "ar": "📋 معاينة البيانات المُنظَّفة",
        "en": "📋 Cleaned Data Preview",
        "fr": "📋 Aperçu des Données Nettoyées",
        "zh": "📋 清洗数据预览"
    },
    "upload_prompt": {
        "ar": "يرجى رفع ملف بيانات أو تفعيل الوضع التجريبي للبدء.",
        "en": "Please upload a dataset or enable Demo Mode to start.",
        "fr": "Veuillez télécharger un jeu de données ou activer le Mode Démo.",
        "zh": "请上传数据集或启用演示模式开始。"
    },
    "demo_mode": {
        "ar": "🏆 الوضع التجريبي",
        "en": "🏆 Demo Mode",
        "fr": "🏆 Mode Démo",
        "zh": "🏆 演示模式"
    },
    "demo_loaded": {
        "ar": "تم تحميل البيانات التجريبية",
        "en": "Demo Data Loaded",
        "fr": "Données Démo Chargées",
        "zh": "已加载演示数据"
    },
    
    # ============ COMPARISON DASHBOARD ============
    "comparison_title": {
        "ar": "📊 مقارنة قبل وبعد التنظيف",
        "en": "📊 Before & After Comparison",
        "fr": "📊 Comparaison Avant & Après",
        "zh": "📊 清洗前后对比"
    },
    "before_cleaning": {
        "ar": "قبل التنظيف",
        "en": "Before Cleaning",
        "fr": "Avant Nettoyage",
        "zh": "清洗前"
    },
    "after_cleaning": {
        "ar": "بعد التنظيف",
        "en": "After Cleaning",
        "fr": "Après Nettoyage",
        "zh": "清洗后"
    },
    "improvement_msg": {
        "ar": "✨ لقد قمنا بتحسين دقة ملفك بنسبة {pct}%!",
        "en": "✨ We improved your file accuracy by {pct}%!",
        "fr": "✨ Nous avons amélioré la précision de votre fichier de {pct}%!",
        "zh": "✨ 我们将您的文件准确性提高了 {pct}%!"
    },
    "nulls": {
        "ar": "القيم الفارغة",
        "en": "Null Values",
        "fr": "Valeurs Nulles",
        "zh": "空值"
    },
    "duplicates": {
        "ar": "التكرارات",
        "en": "Duplicates",
        "fr": "Doublons",
        "zh": "重复项"
    },
    "outliers": {
        "ar": "القيم الشاذة",
        "en": "Outliers",
        "fr": "Valeurs Aberrantes",
        "zh": "异常值"
    },
    "approve_file": {
        "ar": "✅ اعتماد الملف النهائي",
        "en": "✅ Approve Final File",
        "fr": "✅ Approuver le Fichier Final",
        "zh": "✅ 批准最终文件"
    },
    
    # ============ LOGIC AUDITOR ============
    "logic_auditor_title": {
        "ar": "🔍 كاشف التناقضات المنطقية",
        "en": "🔍 Business Logic Auditor",
        "fr": "🔍 Auditeur de Logique Métier",
        "zh": "🔍 业务逻辑审计"
    },
    "contradictions_found": {
        "ar": "⚠️ وجدنا {count} صفاً فيها تناقض منطقي!",
        "en": "⚠️ Found {count} rows with logical contradictions!",
        "fr": "⚠️ Trouvé {count} lignes avec contradictions logiques!",
        "zh": "⚠️ 发现 {count} 行存在逻辑矛盾!"
    },
    "temporal_contradiction": {
        "ar": "تناقض زمني: تاريخ الشحن يسبق تاريخ الطلب",
        "en": "Temporal contradiction: Ship date before order date",
        "fr": "Contradiction temporelle: Date d'expédition avant date de commande",
        "zh": "时间矛盾:发货日期早于订单日期"
    },
    "fix_options": {
        "ar": "خيارات التصحيح",
        "en": "Fix Options",
        "fr": "Options de Correction",
        "zh": "修复选项"
    },
    "fix_average": {
        "ar": "تصحيح بناءً على متوسط مدة الشحن",
        "en": "Fix based on average shipping duration",
        "fr": "Corriger basé sur durée moyenne d'expédition",
        "zh": "根据平均发货时间修复"
    },
    "fix_swap": {
        "ar": "تبديل التواريخ",
        "en": "Swap dates",
        "fr": "Échanger les dates",
        "zh": "交换日期"
    },
    "fix_delete": {
        "ar": "حذف الصفوف المتناقضة",
        "en": "Delete contradicting rows",
        "fr": "Supprimer les lignes contradictoires",
        "zh": "删除矛盾的行"
    },
    "fix_ignore": {
        "ar": "تجاهل (لا تصحح)",
        "en": "Ignore (don't fix)",
        "fr": "Ignorer (ne pas corriger)",
        "zh": "忽略(不修复)"
    },
    "apply_fix": {
        "ar": "✅ تطبيق التصحيح",
        "en": "✅ Apply Fix",
        "fr": "✅ Appliquer la Correction",
        "zh": "✅ 应用修复"
    },
    "no_contradictions": {
        "ar": "✅ لا توجد تناقضات منطقية! البيانات سليمة.",
        "en": "✅ No logical contradictions! Data is valid.",
        "fr": "✅ Aucune contradiction logique! Données valides.",
        "zh": "✅ 没有逻辑矛盾!数据有效。"
    },

    # ============ ERRORS (unified messages) ============
    "error_file_too_large": {
        "ar": "الملف كبير جداً. الحد الأقصى {max_mb} ميجابايت.",
        "en": "File too large. Maximum {max_mb} MB.",
        "fr": "Fichier trop volumineux. Maximum {max_mb} Mo.",
        "zh": "文件过大。最大 {max_mb} MB。"
    },
    "error_too_many_rows": {
        "ar": "عدد الصفوف يتجاوز الحد ({max_rows:,}). قلل البيانات أو عيّن DDE_MAX_ROWS.",
        "en": "Too many rows (max {max_rows:,}). Reduce data or set DDE_MAX_ROWS.",
        "fr": "Trop de lignes (max {max_rows:,}). Réduisez les données ou définissez DDE_MAX_ROWS.",
        "zh": "行数超出限制(最大 {max_rows:,})。减少数据或设置 DDE_MAX_ROWS。"
    },
    "error_too_many_columns": {
        "ar": "عدد الأعمدة يتجاوز الحد ({max_cols}).",
        "en": "Too many columns (max {max_cols}).",
        "fr": "Trop de colonnes (max {max_cols}).",
        "zh": "列数超出限制(最大 {max_cols})。"
    },
    "error_refresh_failed": {
        "ar": "فشل التحديث. تحقق من الاتصال أو المصدر.",
        "en": "Refresh failed. Check connection or source.",
        "fr": "Échec du rafraîchissement. Vérifiez la connexion ou la source.",
        "zh": "刷新失败。请检查连接或数据源。"
    },
    "error_upload_error": {
        "ar": "خطأ في قراءة الملف. تأكد من صيغة الملف.",
        "en": "Error reading file. Check file format.",
        "fr": "Erreur de lecture du fichier. Vérifiez le format.",
        "zh": "读取文件时出错。请检查文件格式。"
    },
    "error_sql_invalid": {
        "ar": "استعلام غير مسموح (استخدم جملة واحدة فقط).",
        "en": "Invalid query (single statement only).",
        "fr": "Requête non autorisée (une seule instruction).",
        "zh": "无效的查询(仅允许单条语句)。"
    },
    "error_url_invalid": {
        "ar": "رابط غير صالح.",
        "en": "Invalid URL.",
        "fr": "URL invalide.",
        "zh": "无效的URL。"
    },
    "error_generic": {
        "ar": "حدث خطأ. جرب مرة أخرى أو تواصل مع الدعم.",
        "en": "Something went wrong. Try again or contact support.",
        "fr": "Une erreur s'est produite. Réessayez ou contactez le support.",
        "zh": "出错了。请重试或联系支持。"
    },

    # ============ CHATBOT ============
    "chatbot_title": {
        "ar": "💬 محلل البيانات الذكي",
        "en": "💬 AI Data Analyst",
        "fr": "💬 Analyste de Données IA",
        "zh": "💬 AI数据分析师"
    },
    "suggested_questions_caption": {
        "ar": "اقتراحات أسئلة",
        "en": "Suggested questions",
        "fr": "Questions suggérées",
        "zh": "建议问题"
    },
    "chatbot_placeholder": {
        "ar": "اسأل عن بياناتك... مثال: لماذا اعتبرت مبيعات ديسمبر قيم شاذة؟",
        "en": "Ask about your data... Example: Why were December sales considered outliers?",
        "fr": "Posez des questions sur vos données... Exemple: Pourquoi les ventes de décembre sont-elles aberrantes?",
        "zh": "询问您的数据...例如:为什么12月的销售被视为异常值?"
    },
    "chatbot_thinking": {
        "ar": "جاري التحليل...",
        "en": "Analyzing...",
        "fr": "Analyse en cours...",
        "zh": "分析中..."
    },
    
    # ============ EXPORT ============
    "export_title": {
        "ar": "📥 تحميل الملف النهائي",
        "en": "📥 Final Export",
        "fr": "📥 Export Final",
        "zh": "📥 最终导出"
    },
    "export_button": {
        "ar": "📥 تحميل ملف Excel الشامل (البيانات + سجل القرارات)",
        "en": "📥 Download Complete Excel (Data + Decision Log)",
        "fr": "📥 Télécharger Excel Complet (Données + Journal)",
        "zh": "📥 下载完整Excel(数据+决策日志)"
    },
    
    # ============ GENERAL ============
    # ============ SEMANTIC PAGE ============
    "semantic_header": {
        "ar": "📊 لوحة البيانات الشاملة",
        "en": "📊 Universal Data Dashboard",
        "fr": "📊 Tableau de Bord Universel",
        "zh": "📊 通用数据仪表板"
    },
    "detected_metrics_title": {
        "ar": "📊 المقاييس التجارية المكتشفة",
        "en": "📊 Detected Business Metrics",
        "fr": "📊 Métriques Métier Détectées",
        "zh": "📊 检测到的业务指标"
    },
    "top_relationships_title": {
        "ar": "أهم العلاقات (فئة → مقياس)",
        "en": "Top relationships (category → metric)",
        "fr": "Principales relations (catégorie → métrique)",
        "zh": "主要关系(类别→指标)"
    },
    "relationship_discovery_caption": {
        "ar": "كلما زاد explained_pct، زاد تفسير المقياس بواسطة الفئة.",
        "en": "Higher explained_pct means the category explains more of the metric variance.",
        "fr": "Plus explained_pct est élevé, plus la catégorie explique la variance.",
        "zh": "explained_pct 越高,类别对指标方差的解释力越强。"
    },
    "column_confidence_title": {
        "ar": "ثقة الأعمدة",
        "en": "Column confidence",
        "fr": "Confiance des colonnes",
        "zh": "列置信度"
    },
    "no_metrics_found": {
        "ar": "لم يتم اكتشاف مقاييس تجارية من المرادفات أو قاعدة المعرفة.",
        "en": "No business metrics detected from synonyms or knowledge base.",
        "fr": "Aucune métrique métier détectée à partir des synonymes ou de la base de connaissances.",
        "zh": "未从同义词或知识库中检测到业务指标。"
    },
    "training_header": {
        "ar": "💡 التدريب والتغذية الراجعة",
        "en": "💡 Training & Feedback",
        "fr": "💡 Formation & Feedback",
        "zh": "💡 培训与反馈"
    },
    "training_caption": {
        "ar": "ساعد النظام على التعلم! هل هذه التصنيفات صحيحة؟",
        "en": "Help the system learn! Are these classifications correct?",
        "fr": "Aidez le système à apprendre ! Ces classifications sont-elles correctes ?",
        "zh": "帮助系统学习!这些分类正确吗?"
    },
    "manual_correction_expander": {
        "ar": "تصحيح يدوي (تعلم للمرة القادمة)",
        "en": "Manual Correction (Learn for Next Time)",
        "fr": "Correction Manuelle (Apprendre pour la prochaine fois)",
        "zh": "人工修正(下次学习)"
    },
    "select_column": {
        "ar": "اختر العمود",
        "en": "Select Column",
        "fr": "Sélectionner la Colonne",
        "zh": "选择列"
    },
    "correct_type": {
        "ar": "النوع الصحيح",
        "en": "Correct Type",
        "fr": "Type Correct",
        "zh": "正确类型"
    },
    "acting_as_persona": {
        "ar": "التمثيل كشخصية",
        "en": "Acting as Persona",
        "fr": "Agir en tant que Persona",
        "zh": "作为角色"
    },
    "submit_correction": {
        "ar": "إرسال التصحيح",
        "en": "Submit Correction",
        "fr": "Soumettre la Correction",
        "zh": "提交修正"
    },
    "learned_msg": {
        "ar": "✅ تم التعلم! {col} أصبح الآن {type} لـ {persona}.",
        "en": "✅ Learned! {col} is now {type} for {persona}.",
        "fr": "✅ Appris ! {col} est maintenant {type} pour {persona}.",
        "zh": "✅ 已学习!{col} 现在为 {persona} 的 {type}。"
    },
    "conflict_msg": {
        "ar": "⚠️ تم اكتشاف تعارض! تم تجميد هذه القاعدة لمراجعة المسؤول.",
        "en": "⚠️ Conflict Detected! This rule is frozen for Admin review.",
        "fr": "⚠️ Conflit Détecté ! Cette règle est gelée pour révision par l'administrateur.",
        "zh": "⚠️ 检测到冲突!此规则已冻结以供管理员查看。"
    },
    "system_analysis_expander": {
        "ar": "🛠 تحليل النظام (Debug JSON)",
        "en": "🛠 System Analysis (Debug JSON)",
        "fr": "🛠 Analyse du Système (Debug JSON)",
        "zh": "🛠 系统分析 (Debug JSON)"
    },
    "kb_status_caption": {
        "ar": "🧠 قاعدة المعرفة: {count} مقاييس تم تعلمها.",
        "en": "🧠 Knowledge Base: {count} metrics learned.",
        "fr": "🧠 Base de Connaissances : {count} métriques apprises.",
        "zh": "🧠 知识库:已学习 {count} 个指标。"
    },
    "metric_dna_header": {
        "ar": "🧬 سجل الحمض النووي للمقاييس",
        "en": "🧬 Metric DNA Registry",
        "fr": "🧬 Registre ADN des Métriques",
        "zh": "🧬 指标DNA注册表"
    },
    "inspect_metric_dna": {
        "ar": "فحص الحمض النووي للمقياس",
        "en": "Inspect Metric DNA",
        "fr": "Inspecter l'ADN de la Métrique",
        "zh": "检查指标DNA"
    },
    "formula": {
        "ar": "المعادلة",
        "en": "Formula",
        "fr": "Formule",
        "zh": "公式"
    },
    "source": {
        "ar": "المصدر",
        "en": "Source",
        "fr": "Source",
        "zh": "来源"
    },
    "tier": {
        "ar": "المستوى",
        "en": "Tier",
        "fr": "Niveau",
        "zh": "层级"
    },
    
    # ============ DASHBOARD PAGE ============
    "dashboard_header": {
        "ar": "📊 لوحة معلومات متعددة الشخصيات",
        "en": "📊 Multi-Persona Dashboard",
        "fr": "📊 Tableau de Bord Multi-Persona",
        "zh": "📊 多角色仪表板"
    },
    "select_persona_view": {
        "ar": "اختر عرض الشخصية",
        "en": "Select Persona View",
        "fr": "Sélectionner la Vue Persona",
        "zh": "选择角色视图"
    },
    "persona_insights_title": {
        "ar": "💡 رؤى {persona}",
        "en": "💡 {persona} Insights",
        "fr": "💡 Insights de {persona}",
        "zh": "💡 {persona} 见解"
    },
    "explain_btn": {
        "ar": "شرح",
        "en": "Explain",
        "fr": "Expliquer",
        "zh": "解释"
    },
    "no_insights_persona": {
        "ar": "لم يتم العثور على رؤى نقدية لهذه الشخصية.",
        "en": "No critical insights found for this persona.",
        "fr": "Aucun insight critique trouvé pour ce persona.",
        "zh": "未发现该角色的关键见解。"
    },
    "dashboard_mode": {
        "ar": "وضع لوحة المعلومات",
        "en": "Dashboard Mode",
        "fr": "Mode Tableau de Bord",
        "zh": "仪表板模式"
    },
    "d_view_locked": {
        "ar": "طريقة العرض مؤمنة لـ",
        "en": "View Locked to",
        "fr": "Vue verrouillée sur",
        "zh": "视图锁定为"
    },
    "mode_persona": {
        "ar": "عرض الشخصية",
        "en": "Persona View",
        "fr": "Vue Persona",
        "zh": "角色视图"
    },
    "mode_custom": {
        "ar": "المستكشف المخصص",
        "en": "Custom Explorer",
        "fr": "Explorateur Personnalisé",
        "zh": "自定义资源管理器"
    },
    "mode_ai": {
        "ar": "✨ تفاعلي بالذكاء الاصطناعي (جديد)",
        "en": "✨ AI Interactive (New)",
        "fr": "✨ Interactif par IA (Nouveau)",
        "zh": "✨ AI 交互(新)"
    },
    
    # ============ ADMIN PAGE ============
    "admin_header": {
        "ar": "🔒 غرفة التحكم الإدارية",
        "en": "🔒 Admin Control Room",
        "fr": "🔒 Salle de Contrôle Admin",
        "zh": "🔒 管理员控制室"
    },
    "admin_access_granted": {
        "ar": "تم منح الوصول للمسؤول",
        "en": "Admin Access Granted",
        "fr": "Accès Admin Accordé",
        "zh": "管理员访问权限已授予"
    },
    "tab_golden_rules": {
        "ar": "🛡️ القواعد الذهبية",
        "en": "🛡️ Golden Rules",
        "fr": "🛡️ Règles d'Or",
        "zh": "🛡️ 金科玉律"
    },
    "tab_conflicts": {
        "ar": "⚠️ التعارضات والاقتراحات",
        "en": "⚠️ Conflicts & Suggestions",
        "fr": "⚠️ Conflits & Suggestions",
        "zh": "⚠️ 冲突与建议"
    },
    "tab_fingerprints": {
        "ar": "📑 بصمات الملفات",
        "en": "📑 File Fingerprints",
        "fr": "📑 Empreintes de Fichiers",
        "zh": "📑 文件指纹"
    },
    "manage_rules_title": {
        "ar": "إدارة القواعد الذهبية",
        "en": "Manage Golden Rules",
        "fr": "Gérer les Règles d'Or",
        "zh": "管理金科玉律"
    },
    "no_rules_yet": {
        "ar": "لا توجد قواعد {target} بعد.",
        "en": "No {target} rules yet.",
        "fr": "Pas encore de règles {target}.",
        "zh": "尚无 {target} 规则。"
    },
    "btn_delete": {
        "ar": "حذف",
        "en": "Delete",
        "fr": "Supprimer",
        "zh": "删除"
    },
    "pending_suggestions_title": {
        "ar": "الاقتراحات والتعارضات المعلقة",
        "en": "Pending Suggestions & Conflicts",
        "fr": "Suggestions & Conflits en attente",
        "zh": "待处理的建议与冲突"
    },
    "col_label": {
        "ar": "العمود",
        "en": "Column",
        "fr": "Colonne",
        "zh": "列"
    },
    "current_label": {
        "ar": "الحالي",
        "en": "Current",
        "fr": "Actuel",
        "zh": "当前"
    },
    "proposed_label": {
        "ar": "المقترح",
        "en": "Proposed",
        "fr": "Proposé",
        "zh": "建议"
    },
    "status_label": {
        "ar": "الحالة",
        "en": "Status",
        "fr": "Statut",
        "zh": "状态"
    },
    "btn_keep_original": {
        "ar": "الإبقاء على الأصلي",
        "en": "Keep Original",
        "fr": "Garder l'Original",
        "zh": "保留原始值"
    },
    "btn_accept_new": {
        "ar": "قبول الجديد",
        "en": "Accept New",
        "fr": "Accepter le Nouveau",
        "zh": "接受新值"
    },
    "user_suggestions_title": {
        "ar": "💡 اقتراحات المستخدمين",
        "en": "💡 User Suggestions",
        "fr": "💡 Suggestions des Utilisateurs",
        "zh": "💡 用户建议"
    },
    "btn_approve": {
        "ar": "موافقة",
        "en": "Approve",
        "fr": "Approuver",
        "zh": "批准"
    },
    "btn_reject": {
        "ar": "رفض",
        "en": "Reject",
        "fr": "Rejeter",
        "zh": "拒绝"
    },
    "no_suggestions_msg": {
        "ar": "لا توجد اقتراحات معلقة.",
        "en": "No pending suggestions.",
        "fr": "Aucune suggestion en attente.",
        "zh": "没有待处理的建议。"
    },
    "fingerprints_title": {
        "ar": "بصمات الملفات المعروفة",
        "en": "Known File Fingerprints",
        "fr": "Empreintes de Fichiers Connues",
        "zh": "已知文件指纹"
    },
    "no_fingerprints_msg": {
        "ar": "لا توجد بصمات مخزنة.",
        "en": "No fingerprints stored.",
        "fr": "Aucune empreinte stockée.",
        "zh": "没有存储的指纹。"
    },
    "timestamp_label": {
        "ar": "الطابع الزمني",
        "en": "Timestamp",
        "fr": "Horodatage",
        "zh": "时间戳"
    },
    "metrics_label": {
        "ar": "المقاييس",
        "en": "Metrics",
        "fr": "Métriques",
        "zh": "指标"
    },
    "btn_forget_fp": {
        "ar": "نسيان البصمة",
        "en": "Forget Fingerprint",
        "fr": "Oublier l'Empreinte",
        "zh": "删除指纹"
    },
    "no_pending_suggestions": {
        "ar": "لا توجد اقتراحات معلقة حالياً. كل المعرفة محدثة.",
        "en": "No pending suggestions to review. All system knowledge is up to date.",
        "fr": "Aucune suggestion en attente.",
        "zh": "没有待处理的建议。"
    },
    "check_golden_rules_msg": {
        "ar": "إذا رفعت ملفاً ولم تجد شيئاً هنا، فربما لأن المنصة تعرفت على هذه الأعمدة مسبقاً، ستجدها في تبويب 'Golden Rules'.",
        "en": "If you uploaded a file and see nothing here, it's likely because the system already knows these columns. Check the 'Golden Rules' tab.",
        "fr": "Vérifiez les règles d'or.",
        "zh": "请检查黄金规则。"
    },
    "performance_sampling_msg": {
        "ar": "بياناتك كبيرة جداً! قمنا بأخذ عينة ذكية (100 ألف صف) لتسريع الرسم البياني دون التأثير على الدقة.",
        "en": "Dataset is huge! We've used smart sampling (100k rows) to keep the charts fast without losing accuracy.",
        "fr": "Le jeu de données est énorme ! Nous avons utilisé un échantillonnage intelligent.",
        "zh": "数据集很大!我们使用了智能采样。"
    },
    
    # ============ EXCEL EXPORT ============
    "sheet_cleaned_name": {
        "ar": "البيانات المنظفة",
        "en": "Cleaned Data",
        "fr": "Données Nettoyées",
        "zh": "清洗后的数据"
    },
    "sheet_log_name": {
        "ar": "سجل القرارات",
        "en": "Decision Log",
        "fr": "Journal de Décision",
        "zh": "决策日志"
    },
    "export_description_title": {
        "ar": "📦 ملف Excel يحتوي على:",
        "en": "📦 Excel file contains:",
        "fr": "📦 Le fichier Excel contient :",
        "zh": "📦 Excel 文件包含:"
    },
    "sheet_1": {
        "ar": "الصفحة 1",
        "en": "Page 1",
        "fr": "Page 1",
        "zh": "第 1 页"
    },
    "sheet_2": {
        "ar": "الصفحة 2",
        "en": "Page 2",
        "fr": "Page 2",
        "zh": "第 2 页"
    },
    "col_step": {
        "ar": "الخطوة",
        "en": "Step",
        "fr": "Étape",
        "zh": "步骤"
    },
    "col_action": {
        "ar": "الإجراء المتخذ",
        "en": "Action Taken",
        "fr": "Action Entreprise",
        "zh": "采取的操作"
    },
    "col_affected": {
        "ar": "البيانات المتأثرة",
        "en": "Affected Data",
        "fr": "Données Affectées",
        "zh": "受影响的数据"
    },
    "col_evidence": {
        "ar": "الأدلة (الأعمدة المرجعية)",
        "en": "Evidence (Reference Columns)",
        "fr": "Preuve (Colonnes de Référence)",
        "zh": "证据(参考列)"
    },
    "col_rows": {
        "ar": "الصفوف المتأثرة",
        "en": "Rows Affected",
        "fr": "Lignes Affectées",
        "zh": "受影响的行数"
    },
    "col_algo": {
        "ar": "القاعدة التقنية",
        "en": "Technical Rule",
        "fr": "Règle Technique",
        "zh": "技术规则"
    },
    "col_insight": {
        "ar": "رؤية الذكاء الاصطناعي",
        "en": "AI Insight",
        "fr": "Insight IA",
        "zh": "AI 见解"
    },
    "col_confidence": {
        "ar": "درجة الثقة",
        "en": "Confidence Score",
        "fr": "Score de Confiance",
        "zh": "置信度"
    },
    "col_time": {
        "ar": "التوقيت",
        "en": "Timing",
        "fr": "Temps",
        "zh": "时间戳"
    },
    
    # ============ CLEANER STEPS (13-STEP V3) ============
    "step_1_name": {"ar": "1. فحص الأمان", "en": "1. Safety Check", "fr": "1. Contrôle de Sécurité", "zh": "1. 安全检查"},
    "step_2_name": {"ar": "2. توحيد الأنواع", "en": "2. Type Normalization", "fr": "2. Normalisation des Types", "zh": "2. 类型标准化"},
    "step_3_name": {"ar": "3. حذف الفارغ", "en": "3. Noise Removal", "fr": "3. Suppression du Bruit", "zh": "3. 噪声消除"},
    "step_4_name": {"ar": "4. التنبؤ بالأبعاد", "en": "4. Predictive Imputation", "fr": "4. Imputation Prédictive", "zh": "4. 预测性插值"},
    "step_5_name": {"ar": "5. إكمال البيانات", "en": "5. Statistical Imputation", "fr": "5. Imputation Statistique", "zh": "5. 统计插值"},
    "step_6_name": {"ar": "6. حذف التكرار", "en": "6. Exact Deduplication", "fr": "6. Déduplication Exacte", "zh": "6. 精确去重"},
    "step_7_name": {"ar": "7. التناقض السلوكي", "en": "7. Behavioral Anomaly", "fr": "7. Anomalie Comportementale", "zh": "7. 行为异常"},
    "step_8_name": {"ar": "8. القيم المتطرفة", "en": "8. Outlier Control", "fr": "8. Contrôle des Valeurs Aberrantes", "zh": "8. 异常值控制"},
    "step_9_name": {"ar": "9. معايرة النصوص", "en": "9. Text Standardization", "fr": "9. Standardisation de Texte", "zh": "9. 文本标准化"},
    "step_10_name": {"ar": "10. التدقيق المنطقي", "en": "10. Logic Validation", "fr": "10. Validation Logique", "zh": "10. 逻辑验证"},
    "step_11_name": {"ar": "11. إثراء البيانات", "en": "11. External Enrichment", "fr": "11. Enrichissement Externe", "zh": "11. 外部增强"},
    "step_12_name": {"ar": "12. هندسة الميزات", "en": "12. Feature Engineering", "fr": "12. Ingénierie des Caractéristiques", "zh": "12. 特征工程"},
    "step_13_name": {"ar": "13. الخطة الاستراتيجية", "en": "13. Strategy Finalize", "fr": "13. Finalisation Stratégique", "zh": "13. 战略最终确定"},

    "insight_step_1": {"ar": "تم التحقق من سلامة البنية الأساسية للبيانات.", "en": "The basic data structure integrity has been verified.", "fr": "L'intégrité de la structure de base des données a été vérifiée.", "zh": "基础数据结构完整性已验证。"},
    "insight_step_2": {"ar": "تم تصحيح أنواع البيانات لضمان دقة العمليات الحسابية.", "en": "Data types corrected to ensure calculation accuracy.", "fr": "Types de données corrigés pour assurer la précision des calculs.", "zh": "已校正数据类型以确保计算准确性。"},
    "insight_step_3": {
        "ar": "حذف الأعمدة غير المفيدة لتقليل الضجيج في البيانات.",
        "en": "Removed useless columns to reduce data noise.",
        "fr": "Suppression des colonnes inutiles pour réduire le bruit des données.",
        "zh": "删除了无用的列,以减少数据噪声。"
    },
    "insight_step_4": {"ar": "استخدام الذكاء الاصطناعي للتنبؤ بالقيم المفقودة بناءً على العلاقات الدلالية.", "en": "Using AI to predict missing values based on semantic relations.", "fr": "Utilisation de l'IA pour prédire les valeurs manquantes sur la base des relations sémantiques.", "zh": "使用 AI 根据语义关系预测缺失值。"},
    "insight_step_5": {"ar": "ملء الفراغات المتبقية باستخدام المتوسطات والوسائط الإحصائية.", "en": "Fill remaining gaps using statistical means and medians.", "fr": "Comblement des lacunes restantes à l'aide de moyennes et de médianes statistiques.", "zh": "使用统计均值和中位数填充剩余空白。"},
    "insight_step_6": {"ar": "ضمان تفرد كل سجل لحماية دقة النتائج الإجمالية.", "en": "Ensured each record's uniqueness to protect overall results.", "fr": "Assuré l'unicité de chaque enregistrement pour protéger les résultats globaux.", "zh": "确保每个记录的唯一性,以保护整体结果。"},
    "insight_step_6": {"ar": "ضمان تفرد كل سجل لحماية دقة النتائج الإجمالية.", "en": "Ensured each record's uniqueness to protect overall results.", "fr": "Assuré l'unicité de chaque enregistrement pour protéger les résultats globaux.", "zh": "确保每个记录的唯一性,以保护整体结果。"},
    "insight_step_7": {"ar": "كشف الاحتيال وتناقض البيانات السلوكية (مثل تكرار المعرفات ببيانات مختلفة).", "en": "Detected fraud and behavioral data conflicts (e.g., repeating IDs with diff data).", "fr": "Détection de la fraude et des conflits de données comportementales.", "zh": "检测到欺诈和行为数据冲突。"},
    "insight_step_8": {"ar": "عزل أو تقييد القيم الشاذة لمنع تشويه التحليل الإحصائي.", "en": "Isolated or capped outliers to prevent statistical skewing.", "fr": "Isolé ou plafonné les valeurs aberrantes pour éviter de fausser les statistiques.", "zh": "隔离或限制异常值,以防止统计偏移。"},
    "insight_step_9": {"ar": "توحيد صياغة النصوص لضمان دقة التصنيف والبحث.", "en": "Standardized text formatting for accurate categorization and search.", "fr": "Formatage de texte standardisé pour une catégorisation précise.", "zh": "标准化的文本格式以实现准确分类。"},
    "insight_step_10": {"ar": "التحقق من العلاقات المنطقية (مثل تاريخ الشحن لا يسبق الطلب).", "en": "Verified logical relations (e.g., ship date not before order date).", "fr": "Vérification des relations logiques.", "zh": "已验证逻辑关系。"},
    "insight_step_11": {"ar": "إثراء البيانات بخواص زمنية مثل العطلات الرسمية وعطلات نهاية الأسبوع.", "en": "Added external variables like public holidays and weekends.", "fr": "Ajout de variables externes comme les jours fériés et les week-ends.", "zh": "添加了公共假期和周末等外部变量。"},
    "insight_step_12": {"ar": "استحداث ميزات تحليلية جديدة (RFM) ومؤشرات النمو الشهري.", "en": "Developed new analytical features (RFM) and monthly growth indices.", "fr": "Développement de nouvelles caractéristiques analytiques (RFM).", "zh": "开发了新的分析功能 (RFM)。"},
    "insight_step_13": {"ar": "توليد مذكرات استراتيجية وتحويل البيانات إلى خطة عمل تنفيذية.", "en": "Generating strategic memos and turning data into an actionable plan.", "fr": "Génération de mémos stratégiques et transformation des données en plan d'action.", "zh": "生成战略备忘录并将数据转化为可操作的计划。"},
    "integrity_failure": {
        "ar": "العملية توقفت: فشل اختبار السلامة (تعارض في الهيكل)",
        "en": "Process stopped: Integrity failure (Structure conflict)",
        "fr": "Processus arrêté : Échec d'intégrité (Conflit de structure)",
        "zh": "流程停止:完整性失败(结构冲突)"
    },
    "cleaning_in_progress": {
        "ar": "جاري تدقيق البيانات...",
        "en": "Auditing data...",
        "fr": "Audit des données en cours...",
        "zh": "正在审计数据..."
    },
    "audit_log": {
        "ar": "سجل التدقيق",
        "en": "Audit Log",
        "fr": "Journal d'Audit",
        "zh": "审计日志"
    },
    "initial_audit": {
        "ar": "🔍 التدقيق الأولي",
        "en": "🔍 Initial Audit",
        "fr": "🔍 Audit Initial",
        "zh": "🔍 初步审计"
    },
    "rows": {
        "ar": "الصفوف",
        "en": "Rows",
        "fr": "Lignes",
        "zh": "行数"
    },
    "columns": {
        "ar": "الأعمدة",
        "en": "Columns",
        "fr": "Colonnes",
        "zh": "列数"
    },
    "engine_config": {
        "ar": "⚙️ إعدادات المحرك",
        "en": "⚙️ Engine Configuration",
        "fr": "⚙️ Configuration du Moteur",
        "zh": "⚙️ 引擎配置"
    },
    "intel_mode": {
        "ar": "وضع الذكاء",
        "en": "Intelligence Mode",
        "fr": "Mode d'Intelligence",
        "zh": "智能模式"
    },
    "mode_stat": {
        "ar": "قياسي (إحصائي)",
        "en": "Standard (Statistical)",
        "fr": "Standard (Statistique)",
        "zh": "标准(统计)"
    },
    "mode_ai": {
        "ar": "متقدم (مدعوم بالذكاء الاصطناعي)",
        "en": "Advanced (AI-Enhanced)",
        "fr": "Avancé (Amélioré par l'IA)",
        "zh": "高级(AI增强)"
    },
    "impute_logic": {
        "ar": "منطق إكمال البيانات",
        "en": "Imputation Logic",
        "fr": "Logique d'Imputation",
        "zh": "插值逻辑"
    },
    "impute_smart": {
        "ar": "ذكي (KNN)",
        "en": "Smart (KNN)",
        "fr": "Intelligent (KNN)",
        "zh": "智能 (KNN)"
    },
    "execute_engine": {
        "ar": "🚀 تشغيل محرك القرار",
        "en": "🚀 Execute Decision Engine",
        "fr": "🚀 Exécuter le Moteur de Décision",
        "zh": "🚀 执行决策引擎"
    },
    
    "clean_first": {
        "ar": "يرجى تنظيف البيانات أولاً.",
        "en": "Clean data first.",
        "fr": "Nettoyez d'abord les données.",
        "zh": "请先清洗数据。"
    },
    "success": {
        "ar": "✅ تم بنجاح!",
        "en": "✅ Success!",
        "fr": "✅ Succès!",
        "zh": "✅ 成功!"
    },
    "next_best_action_caption": {
        "ar": "اقتراح الخطوة التالية",
        "en": "Next step suggestion",
        "fr": "Suggestion d'étape suivante",
        "zh": "下一步建议"
    },
    "go_btn": {
        "ar": "انتقل",
        "en": "Go",
        "fr": "Aller",
        "zh": "前往"
    },
    "detected_domain": {
        "ar": "نوع البيانات المكتشف",
        "en": "Detected domain",
        "fr": "Domaine détecté",
        "zh": "检测到的领域"
    },
    "import_data_warning": {
        "ar": "يرجى استيراد البيانات أولاً لتمكين وضع الإدارة.",
        "en": "Please import data first to enable Management Mode.",
        "fr": "Veuillez d'abord importer les données pour activer le mode gestion.",
        "zh": "请先导入数据以启用管理模式。"
    },
    "strategic_memo_title": {
        "ar": "📋 مذكرة التوصيات الاستراتيجية (AI)",
        "en": "📋 Strategic Recommendations Memo (AI)",
        "fr": "📋 Mémo de Recommandations Stratégiques (IA)",
        "zh": "📋 战略建议备忘录 (AI)"
    },
    "profit_leakage": {
        "ar": "تسرب الأرباح",
        "en": "Profitability Leakage",
        "fr": "Fuite de Rentabilité",
        "zh": "盈利流失"
    },
    "profit_leakage_desc": {
        "ar": "لاحظت أن وسيلة الشحن ({mode}) تسجل أقل متوسط أرباح؛ أنصح بمراجعة العقود اللوجستية لهذا المسار.",
        "en": "Observed that shipping mode ({mode}) records the lowest average profit; recommend reviewing logistics contracts for this path.",
        "fr": "Remarqué que le mode d'expédition ({mode}) enregistre le profit moyen le plus bas ; recommande de réviser les contrats logistiques pour ce trajet.",
        "zh": "观察到运送方式 ({mode}) 的平均利润最低;建议审查该路径的物流合同。"
    },
    "segment_focus": {
        "ar": "فرصة الاستهداف",
        "en": "Segmentation Opportunity",
        "fr": "Opportunité de Segmentation",
        "zh": "细分机会"
    },
    "segment_focus_desc": {
        "ar": "تشكل فئة الـ Platinum نسبة {pct}% من عملائك؛ ركز حملاتك القادمة عليهم لتعظيم العائد بمجهود أقل.",
        "en": "The Platinum segment constitutes {pct}% of your customers; focus your next campaigns on them to maximize ROI with less effort.",
        "fr": "Le segment Platinum constitue {pct}% de vos clients ; concentrez vos prochaines campagnes sur eux pour maximiser le ROI avec moins d'effort.",
        "zh": "白金客户群占您客户的 {pct}%;将您的下一次营销活动重点放在他们身上,以较少的努力实现投资回报率最大化。"
    },
    "growth_trend": {
        "ar": "زخم النمو",
        "en": "Growth Momentum",
        "fr": "Élan de Croissance",
        "zh": "增长动能"
    },
    "growth_trend_desc": {
        "ar": "متوسط النمو الشهري المسجل هو {val}%؛ النظام يتوقع استمرار هذا الاتجاه إذا استقرت عوامل العرض.",
        "en": "The recorded average monthly growth is {val}%; the system expects this trend to continue if supply factors stabilize.",
        "fr": "La croissance mensuelle moyenne enregistrée est de {val}% ; le système prévoit que cette tendance se poursuivra si les facteurs d'approvisionnement se stabilisent.",
        "zh": "记录的月平均增长率为 {val}%;如果供应因素稳定,系统预计这一趋势将持续。"
    },
    "memo_footer": {
        "ar": "تم إنشاء هذه التوصيات بناءً على تحليل الأنماط في بياناتك النظيفة.",
        "en": "These recommendations were generated based on pattern analysis in your cleaned data.",
        "fr": "Ces recommandations ont été générées sur la base d'une analyse des schémas de vos données nettoyées.",
        "zh": "这些建议是根据您清洗后的数据中的模式分析生成的。"
    },
    "relationship_analytics": {"ar": "تحليلات الارتباط", "en": "Relationship Analytics", "fr": "Analytique des Relations", "zh": "关系分析"},
    "correlation_heatmap_title": {"ar": "خريطة الحرارة للارتباط الإحصائي", "en": "Statistical Correlation Heatmap", "fr": "Carte thermique de corrélation statistique", "zh": "统计相关性热图"},
    "top_relationships": {"ar": "أقوى العلاقات المكتشفة", "en": "Strongest Detected Relationships", "fr": "Relations les plus fortes détectées", "zh": "检测到的最强关系"},
    "sheet_analytics_name": {"ar": "تحليل العلاقات", "en": "Relationship Analytics", "fr": "Analytique des Relations", "zh": "关系分析"},
    "no_correlation_data": {"ar": "لا توجد بيانات رقمية كافية لحساب الارتباط.", "en": "Not enough numeric data to calculate correlation.", "fr": "Pas assez de données numériques pour calculer la corrélation.", "zh": "没有足够的数字数据来计算相关性。"},
    "error": {
        "ar": "❌ حدث خطأ",
        "en": "❌ An error occurred",
        "fr": "❌ Une erreur s'est produite",
        "zh": "❌ 发生错误"
    },
    "persona_manager": {
        "ar": "نظرة عامة على الأعمال 💎",
        "en": "Business Snapshot 💎",
        "fr": "Aperçu de l'Entreprise 💎",
        "zh": "业务概览 💎"
    },
    "analyst": {
        "ar": "محلل البيانات 🕵️‍♂️",
        "en": "Data Analyst",
        "fr": "Analyste de Données",
        "zh": "数据分析师"
    },
    "employee": {
        "ar": "الموظف التشغيلي 👷",
        "en": "Regular Employee",
        "fr": "Employé Régulier",
        "zh": "普通员工"
    },
    "refresh_btn": {
        "ar": "🔄 تحديث شامل للبيانات",
        "en": "🔄 Global Data Refresh",
        "fr": "🔄 Actualisation Globale des Données",
        "zh": "🔄 全局数据刷新"
    },
    "live_correction_title": {
        "ar": "🧩 تصحيح البيانات المباشرة",
        "en": "🧩 Live Data Correction",
        "fr": "🧩 Correction des Données en Direct",
        "zh": "🧩 实时数据修正"
    },
    "select_col_to_fix": {
        "ar": "اختر العمود للتصنيف",
        "en": "Select Column to Re-classify",
        "fr": "Sélectionner la Colonne à Reclasser",
        "zh": "选择要重新分类的列"
    },
    "agg_type_label": {
        "ar": "نوع العملية الحسابية (للمؤشرات)",
        "en": "Aggregation Type (For Metrics)",
        "fr": "Type d'Agrégation (Pour les Métriques)",
        "zh": "聚合类型(用于指标)"
    },
    "x_axis_label": {
        "ar": "المحور الأفقي (الفئة)",
        "en": "X-Axis (Category)",
        "fr": "Axe X (Catégorie)",
        "zh": "X轴(类别)"
    },
    "y_axis_label": {
        "ar": "المحور الرأسي (الرقم الـY)",
        "en": "Y-Axis (Numeric)",
        "fr": "Axe Y (Numérique)",
        "zh": "Y轴(数字)"
    },
    "rows_to_show": {
        "ar": "عدد العناصر للمعالجة",
        "en": "Rows to Process/Display",
        "fr": "Lignes à Afficher",
        "zh": "要显示的行数"
    },
    "custom_metric_title": {
        "ar": "🧪 ملعب المؤشرات المخصصة (Custom Metric Play)",
        "en": "🧪 Custom Metric Playground",
        "fr": "🧪 Terrain de jeu des métriques",
        "zh": "🧪 自定义指标区域"
    },
    "algo_label": {
        "ar": "المعادلة المستخدمة:",
        "en": "Algorithm Used:",
        "fr": "Algorithme Utilisé:",
        "zh": "使用的算法:"
    },
    "insight_label": {
        "ar": "💡 رؤية سريعة:",
        "en": "💡 Quick Insight:",
        "fr": "💡 Aperçu Rapide:",
        "zh": "💡 快速洞察:"
    },
}


def t(key: str, lang: str = "ar", **kwargs) -> str:
    """
    Get translation for a key in the specified language.
    
    Args:
        key: Translation key
        lang: Language code (ar, en, fr, zh)
        **kwargs: Format arguments for string interpolation
        
    Returns:
        Translated string or key if not found
    """
    if key not in TRANSLATIONS:
        return key
    
    translation = TRANSLATIONS[key].get(lang, TRANSLATIONS[key].get("en", key))
    
    if kwargs:
        try:
            translation = translation.format(**kwargs)
        except KeyError:
            pass

    return _strip_visual_symbols(translation)


def get_direction(lang: str) -> str:
    """Returns 'rtl' for Arabic, 'ltr' for others."""
    return "rtl" if lang in RTL_LANGUAGES else "ltr"


def get_language_options() -> list:
    """Returns list of (code, name) tuples for language selector."""
    return [(code, _strip_visual_symbols(name)) for code, name in LANGUAGES.items()]


_ICON_PATTERN = re.compile(
    r"[\U0001F1E6-\U0001F1FF\U0001F300-\U0001FAFF\u200D\uFE0F\u2190-\u21FF\u2300-\u23FF\u2460-\u27BF]"
)


def _strip_visual_symbols(value: str) -> str:
    """Remove icon-like symbols that can render as garbled boxes on some systems."""
    cleaned = _ICON_PATTERN.sub("", value or "")
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned

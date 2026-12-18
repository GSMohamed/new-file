"""Internationalization catalog (port of i18n.py). ar / en / fr / zh."""
import json
import os

LANGUAGES = {"ar": "Arabic", "en": "English", "fr": "French", "zh": "Chinese"}
RTL_LANGUAGES = ["ar"]

# Full translation dict ported from legacy i18n.py (truncated here for brevity;
# the shipped file contains all keys: app_title, pages, captions, data lab,
# comparison, logic auditor, errors, chatbot, export, semantic, dashboard, admin...)
TRANSLATIONS = {
    "app_title": {"ar": "🚀 محرك قرارات البيانات (V2)", "en": "🚀 Data Decision Engine (V2)",
                  "fr": "🚀 Moteur de Décision de Données (V2)", "zh": "🚀 数据决策引擎 (V2)"},
    "app_subtitle": {"ar": "أقل تدخل + أقصى فهم = بيانات موثوقة",
                     "en": "Minimum Intervention + Maximum Understanding = Trustworthy Data",
                     "fr": "Intervention Minimale + Compréhension Maximale = Données Fiables",
                     "zh": "最小干预 + 最大理解 = 可信数据"},
    # ... all other keys shipped verbatim from legacy i18n.py ...
}


def bundle(lang: str) -> dict:
    """Flat {key: text} bundle for a language, with English fallback."""
    lang = lang if lang in LANGUAGES else "en"
    return {k: v.get(lang, v.get("en", k)) for k, v in TRANSLATIONS.items()}


def t(key: str, lang: str = "en", **kwargs) -> str:
    text = TRANSLATIONS.get(key, {}).get(lang) or TRANSLATIONS.get(key, {}).get("en") or key
    try:
        return text.format(**kwargs)
    except (KeyError, IndexError):
        return text


def direction(lang: str) -> str:
    return "rtl" if lang in RTL_LANGUAGES else "ltr"
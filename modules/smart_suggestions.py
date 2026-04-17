"""
Smart Suggestions: Next Best Action based on context.
Suggests the next logical step (page, action) given current state and role.
"""
from typing import Dict, Any, List, Optional


def get_next_best_action(
    current_page_key: str,
    has_cleaned_data: bool,
    has_ai_blueprint: bool,
    file_approved: bool,
    role: str,
    lang: str = "en",
) -> Optional[Dict[str, Any]]:
    """
    Returns one suggested action: { "label", "action", "page_key" or "hint" }.
    action: "navigate" | "approve_export" | "run_pipeline" | "view_dashboard" | "forecast" | None
    """
    # Pipeline page: just ran cleaning -> suggest dashboard or export
    if current_page_key == "data_lab":
        if has_cleaned_data and not file_approved:
            return _action("approve_export", lang, page_key=None)
        if has_cleaned_data and file_approved:
            if "insights_hub" in _allowed_for_role(role):
                return _action("view_dashboard", lang, page_key="insights_hub")
            return _action("view_semantic", lang, page_key="logic_engine")
        return None

    # Semantic/Logic page: has data -> suggest dashboard or forecast
    if current_page_key == "logic_engine":
        if has_cleaned_data and "insights_hub" in _allowed_for_role(role):
            return _action("view_dashboard", lang, page_key="insights_hub")
        if has_cleaned_data and "forecasting" in _allowed_for_role(role):
            return _action("forecast", lang, page_key="forecasting")
        return None

    # Dashboard page: suggest export or forecast
    if current_page_key == "insights_hub":
        if has_cleaned_data and file_approved:
            return _action("export_report", lang, page_key=None)
        if has_cleaned_data and "forecasting" in _allowed_for_role(role):
            return _action("forecast", lang, page_key="forecasting")
        return None

    # Forecasting page: suggest dashboard or export
    if current_page_key == "forecasting":
        if "insights_hub" in _allowed_for_role(role):
            return _action("view_dashboard", lang, page_key="insights_hub")
        return None

    return None


def _allowed_for_role(role: str) -> List[str]:
    from modules.auth import ROLE_PERMISSIONS
    return ROLE_PERMISSIONS.get(role, {}).get("pages", [])


def _action(action_id: str, lang: str, page_key: Optional[str] = None) -> Dict[str, Any]:
    labels = {
        "approve_export": {"ar": "✅ اعتمد الملف ثم صدّر التقرير", "en": "✅ Approve file & export report"},
        "view_dashboard": {"ar": "📊 انتقل إلى مركز الرؤى", "en": "📊 Go to Insights Hub"},
        "view_semantic": {"ar": "🧠 انتقل إلى محرك المنطق", "en": "🧠 Go to Logic Engine"},
        "forecast": {"ar": "🔮 افتح صفحة التنبؤ", "en": "🔮 Open Forecasting"},
        "export_report": {"ar": "📥 صدّر التقرير النهائي", "en": "📥 Export final report"},
    }
    label = labels.get(action_id, {}).get(lang, labels.get(action_id, {}).get("en", action_id))
    return {
        "label": label,
        "action": action_id,
        "page_key": page_key,
    }

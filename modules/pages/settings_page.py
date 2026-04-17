from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

import streamlit as st

from modules.domain_packs import get_pack_description, get_pack_options, get_pack_title
from modules.settings_store import load_user_settings, save_user_settings
from modules.startup_checks import run_startup_checks


def _sync_settings_from_disk(user_email: str) -> Dict[str, Any]:
    marker = f"settings_synced::{user_email}"
    if st.session_state.get("_settings_sync_marker") == marker:
        return st.session_state.get("_settings_cached", {})

    stored = load_user_settings(user_email)
    if stored.get("api_key"):
        st.session_state["api_key"] = stored["api_key"]
    if stored.get("domain_pack"):
        st.session_state["selected_domain_pack"] = stored["domain_pack"]

    st.session_state["_settings_sync_marker"] = marker
    st.session_state["_settings_cached"] = stored
    return stored


def _copy(lang: str) -> Dict[str, str]:
    if lang == "ar":
        return {
            "title": "الإعدادات",
            "caption": "إدارة مفتاح API وفحوصات التشغيل وتفضيلات الحزمة.",
            "api_title": "وصول API",
            "api_caption": "يتم الحفظ محليًا في `data/user_settings.json` لهذا المستخدم.",
            "api_label": "مفتاح API للذكاء الاصطناعي",
            "save_key": "حفظ المفتاح",
            "clear_key": "مسح المفتاح",
            "saved_key": "تم حفظ المفتاح.",
            "removed_key": "تمت إزالة المفتاح.",
            "pack_title": "حزمة المجال",
            "pack_label": "الحزمة النشطة",
            "save_prefs": "حفظ التفضيلات",
            "saved_prefs": "تم حفظ التفضيلات.",
            "checks_title": "فحوصات التشغيل",
            "pass": "نجح",
            "warn": "تحذيرات",
            "fail": "أخطاء",
        }

    return {
        "title": "Settings",
        "caption": "Manage API key, startup diagnostics, and domain pack preferences.",
        "api_title": "API Access",
        "api_caption": "Stored locally in `data/user_settings.json` for this user.",
        "api_label": "AI API Key",
        "save_key": "Save API Key",
        "clear_key": "Clear API Key",
        "saved_key": "API key saved.",
        "removed_key": "API key removed.",
        "pack_title": "Domain Pack",
        "pack_label": "Active pack",
        "save_prefs": "Save Preferences",
        "saved_prefs": "Preferences saved.",
        "checks_title": "Startup Checks",
        "pass": "Pass",
        "warn": "Warnings",
        "fail": "Failures",
    }


def render_settings_page(current_user: Dict[str, Any], ai_config, lang: str) -> None:
    copy = _copy(lang)
    st.header(copy["title"])
    st.caption(copy["caption"])

    user_email = current_user.get("email", "").strip().lower()
    stored = _sync_settings_from_disk(user_email)

    if st.session_state.get("_settings_form_user") != user_email:
        st.session_state["_settings_form_user"] = user_email
        st.session_state["settings_api_key_input"] = st.session_state.get("api_key", "")

    with st.container(border=True):
        st.markdown(f"### {copy['api_title']}")
        st.caption(copy["api_caption"])
        st.text_input(
            copy["api_label"],
            type="password",
            key="settings_api_key_input",
            placeholder="sk-...",
        )
        c1, c2 = st.columns(2)
        if c1.button(copy["save_key"], key="save_api_key_btn", use_container_width=True):
            api_key = (st.session_state.get("settings_api_key_input") or "").strip()
            st.session_state["api_key"] = api_key
            if api_key:
                ai_config.initialize(api_key)
            payload = dict(stored or {})
            payload["api_key"] = api_key
            payload["updated_at"] = datetime.utcnow().isoformat() + "Z"
            save_user_settings(user_email, payload)
            st.session_state["_settings_cached"] = payload
            st.success(copy["saved_key"])

        if c2.button(copy["clear_key"], key="clear_api_key_btn", use_container_width=True):
            st.session_state["settings_api_key_input"] = ""
            st.session_state["api_key"] = ""
            payload = dict(stored or {})
            payload["api_key"] = ""
            payload["updated_at"] = datetime.utcnow().isoformat() + "Z"
            save_user_settings(user_email, payload)
            st.session_state["_settings_cached"] = payload
            st.info(copy["removed_key"])

    with st.container(border=True):
        st.markdown(f"### {copy['pack_title']}")
        options = get_pack_options()
        if "selected_domain_pack" not in st.session_state or st.session_state["selected_domain_pack"] not in options:
            st.session_state["selected_domain_pack"] = stored.get("domain_pack", "generic") if stored else "generic"

        selected = st.selectbox(
            copy["pack_label"],
            options=options,
            index=options.index(st.session_state["selected_domain_pack"]) if st.session_state["selected_domain_pack"] in options else 0,
            format_func=lambda pid: get_pack_title(pid),
            key="settings_domain_pack_select",
        )
        st.caption(get_pack_description(selected))

        if st.button(copy["save_prefs"], key="save_preferences_btn", use_container_width=True):
            st.session_state["selected_domain_pack"] = selected
            payload = dict(stored or {})
            payload["domain_pack"] = selected
            payload["updated_at"] = datetime.utcnow().isoformat() + "Z"
            save_user_settings(user_email, payload)
            st.session_state["_settings_cached"] = payload
            st.success(copy["saved_prefs"])

    with st.container(border=True):
        st.markdown(f"### {copy['checks_title']}")
        report = run_startup_checks()
        summary = report["summary"]
        c_ok, c_warn, c_fail = st.columns(3)
        c_ok.metric(copy["pass"], summary.get("pass", 0))
        c_warn.metric(copy["warn"], summary.get("warn", 0))
        c_fail.metric(copy["fail"], summary.get("fail", 0))

        status_tag = {"pass": "OK", "warn": "WARN", "fail": "FAIL"}
        for item in report["checks"]:
            tag = status_tag.get(item["status"], "INFO")
            st.caption(f"{tag} {item['name']}: {item['details']}")

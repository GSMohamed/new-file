# python -m streamlit run app.py
"""
Data Decision Engine V2
Title: Autonomous Business Intelligence Platform (V2)
Core Philosophy: Minimum Intervention + Maximum Understanding = Trustworthy Data.
"""
import os
import json
import secrets
import html
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

# Load environment variables from .env (optional)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger("dde")

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
import scipy.stats as stats

# Module imports
from modules.cleaner import DataCleaner
from modules.consultant import AIConsultant
from modules.ui import apply_theme, render_ai_insight, render_gold_badge, render_cyber_stepper, render_login_page, render_floating_ai_nexus
from modules.governance import DataGovernance
from modules.semantic import SemanticLayer
from modules.intelligence import InsightEngine
from modules.ai_config import AIConfig
from modules.profiler import DataProfiler
from modules.dashboard import DashboardEngine
from modules.correlation_engine import CorrelationEngine

from modules.rule_architect import RuleBasedArchitect

# Auth & RBAC
from modules.auth import (
    init_auth_state, authenticate, login_user, logout_user, 
    is_authenticated, get_current_role, get_allowed_pages, has_feature, get_role_description,
    authenticate_sso_token, provision_scim_users, set_user_entitlements,
    clear_user_entitlements, get_effective_access_policy, list_users, is_sso_enforced,
    get_user_entitlements, get_permission_catalog, get_login_guard_state,
    get_login_security_summary, clear_login_lock
)

# Learning Lab (Educational Mode)
from modules.learning import (
    AIReasoningLog, SimulationEngine, PortfolioManager,
    render_why_log, render_feedback_card, render_column_dna_card, render_ab_comparison, render_portfolio_sidebar
)

# Collaboration (Corporate Mode)
from modules.collaboration import (
    CollaborationEngine, TrustAudit,
    render_comment_section, render_trust_gauge_premium
)

# PDF Export (Executive Reports)
from modules.pdf_export import render_pdf_export_button

# New Feature Imports
from modules.i18n import t, LANGUAGES, get_direction
from modules.comparison import DataComparisonEngine
from modules.logic_auditor import BusinessLogicAuditor
from modules.chatbot import DataChatbot, create_chatbot
from modules.training_lab import BackgroundTrainer, ModerationEngine
from modules.connectors import get_connector
from modules.projects import ProjectManager, get_recent_projects
from modules.config import MAX_FILE_BYTES, MAX_ROWS, MAX_COLUMNS
from modules.errors import handle_error, validate_sql_single_statement, validate_url_basic
from modules.audit_log import log_action, read_audit_entries, export_audit_entries_csv
from modules.smart_suggestions import get_next_best_action
from modules.domain_detector import detect_domain
from modules.proactive_warnings import get_proactive_warnings
from modules.relationship_discovery import discover_relationships
from modules.launchpad import (
    get_industry_templates,
    generate_template_dataset,
    build_template_blueprint,
    summarize_onboarding_status,
    detect_refresh_alerts,
)
from modules.product_analytics import (
    track_product_event,
    get_product_analytics_snapshot,
)
from modules.cache import cache
from modules.performance_hub import (
    LARGE_DATASET_ROWS,
    summarize_dataset,
    build_preaggregated_extract,
)
from modules.monitoring import metrics as system_metrics, health_checker
from modules.operations_dashboard import job_queue, operations_dashboard
from modules.go_live_readiness import calculate_go_live_readiness, export_go_live_report_json
from modules.startup_checks import run_startup_checks
from modules.domain_packs import (
    get_pack_options,
    get_pack_title,
    get_pack_description,
    get_pack_rules,
    resolve_pack_from_domain,
    compute_pack_kpis,
    generate_pack_alerts,
    apply_domain_pack,
)
from modules.settings_store import load_user_settings
from modules.pages.forecasting_page import render_forecasting_page
from modules.pages.research_page import render_research_page
from modules.pages.settings_page import render_settings_page

# Page Config
st.set_page_config(
    page_title="Data Decision Engine V2",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- CRITICAL: Immediate Session State Initialization ---
if 'theme' not in st.session_state:
    st.session_state['theme'] = 'dark'

# ============================================
# DESIGN SYSTEM — Single Source (assets/style.css)
# ============================================
try:
    with open("assets/style.css", encoding="utf-8") as _css_file:
        st.markdown(f"<style>{_css_file.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass


def inject_runtime_theme(theme_name: str):
    """Apply runtime theme tokens after the base stylesheet."""
    dark_css = """
    :root {
        --bg-void: #050816 !important;
        --bg-primary: #0a0f1e !important;
        --bg-secondary: #0d1322 !important;
        --bg-surface: #111827 !important;
        --bg-elevated: #151d32 !important;
        --bg-glass: rgba(17, 24, 39, 0.78) !important;
        --bg-glass-hover: rgba(21, 29, 50, 0.90) !important;
        --bg-card: rgba(15, 23, 42, 0.84) !important;
        --text-primary: #f8fafc !important;
        --text-secondary: #cbd5e1 !important;
        --text-muted: #94a3b8 !important;
        --text-inverse: #07111f !important;
        --border-subtle: rgba(99, 102, 241, 0.16) !important;
        --border-glass: rgba(125, 140, 255, 0.28) !important;
        --border-active: rgba(59, 130, 246, 0.72) !important;
        --panel-shadow: 0 20px 60px rgba(0, 0, 0, 0.38) !important;
    }
    .stApp {
        background:
            linear-gradient(180deg, rgba(59,130,246,0.06), transparent 32rem),
            radial-gradient(ellipse at 12% 0%, rgba(6,182,212,0.10), transparent 42rem),
            radial-gradient(ellipse at 88% 6%, rgba(236,72,153,0.08), transparent 36rem),
            var(--bg-void) !important;
    }
    """
    light_css = """
    :root {
        --bg-void: #f6f8fb !important;
        --bg-primary: #ffffff !important;
        --bg-secondary: #eef4ff !important;
        --bg-surface: #ffffff !important;
        --bg-elevated: #ffffff !important;
        --bg-glass: rgba(255, 255, 255, 0.88) !important;
        --bg-glass-hover: rgba(248, 250, 252, 0.98) !important;
        --bg-card: rgba(255, 255, 255, 0.92) !important;
        --text-primary: #0f172a !important;
        --text-secondary: #334155 !important;
        --text-muted: #64748b !important;
        --text-inverse: #ffffff !important;
        --border-subtle: rgba(37, 99, 235, 0.13) !important;
        --border-glass: rgba(37, 99, 235, 0.20) !important;
        --border-active: rgba(37, 99, 235, 0.58) !important;
        --panel-shadow: 0 20px 50px rgba(15, 23, 42, 0.10) !important;
    }
    .stApp {
        background:
            linear-gradient(180deg, rgba(37,99,235,0.07), transparent 30rem),
            radial-gradient(ellipse at 10% 0%, rgba(6,182,212,0.12), transparent 40rem),
            radial-gradient(ellipse at 90% 5%, rgba(236,72,153,0.08), transparent 34rem),
            var(--bg-void) !important;
    }
    """
    st.markdown(
        f"<style>{light_css if theme_name == 'light' else dark_css}</style>"
        f"<div class='dde-theme-marker dde-theme-{theme_name}'></div>",
        unsafe_allow_html=True,
    )


inject_runtime_theme(st.session_state.get("theme", "dark"))





# Session State
if 'cleaned_data' not in st.session_state:
    st.session_state['cleaned_data'] = None
if 'cleaning_logs' not in st.session_state:
    st.session_state['cleaning_logs'] = None
if 'ai_blueprint' not in st.session_state:
    st.session_state['ai_blueprint'] = None
if 'api_key' not in st.session_state:
    st.session_state['api_key'] = os.environ.get("DDE_API_KEY", "") or os.environ.get("API_KEY", "")
if 'file_fingerprint' not in st.session_state:
    st.session_state['file_fingerprint'] = None
if 'language' not in st.session_state:
    st.session_state['language'] = 'en'
if 'theme' not in st.session_state:
    st.session_state['theme'] = 'dark'
if 'raw_data_backup' not in st.session_state:
    st.session_state['raw_data_backup'] = None
if 'refresh_schedule' not in st.session_state:
    st.session_state['refresh_schedule'] = {
        "enabled": False,
        "interval_minutes": 30,
        "row_change_alert_pct": 25.0,
        "null_change_alert_pct": 10.0,
        "last_run": None,
        "next_run": None,
    }
if 'refresh_alerts' not in st.session_state:
    st.session_state['refresh_alerts'] = []
if 'template_selected' not in st.session_state:
    st.session_state['template_selected'] = "retail"
if 'perf_executor' not in st.session_state:
    st.session_state['perf_executor'] = ThreadPoolExecutor(max_workers=1)
if 'perf_extract_future' not in st.session_state:
    st.session_state['perf_extract_future'] = None
if 'perf_extract_df' not in st.session_state:
    st.session_state['perf_extract_df'] = None
if 'perf_extract_meta' not in st.session_state:
    st.session_state['perf_extract_meta'] = {}
if 'perf_extract_status' not in st.session_state:
    st.session_state['perf_extract_status'] = "idle"
if 'perf_extract_cache_key' not in st.session_state:
    st.session_state['perf_extract_cache_key'] = None
if 'last_tracked_page' not in st.session_state:
    st.session_state['last_tracked_page'] = None
if 'analytics_session_id' not in st.session_state:
    st.session_state['analytics_session_id'] = secrets.token_hex(8)
if 'selected_domain_pack' not in st.session_state:
    st.session_state['selected_domain_pack'] = "generic"
if 'settings_loaded_for' not in st.session_state:
    st.session_state['settings_loaded_for'] = None

# ============================================
# AUTHENTICATION GUARD
# ============================================
init_auth_state()

if not is_authenticated():
    # Show Login Page
    sso_enforced = is_sso_enforced()
    email, password, submit, sso_token, sso_submit = render_login_page(
        authenticate_sso_fn=authenticate_sso_token,
        login_user_fn=login_user,
        log_action_fn=log_action,
        track_event_fn=track_product_event,
        get_login_guard_fn=get_login_guard_state,
        authenticate_fn=authenticate,
        is_sso_enforced_fn=is_sso_enforced,
        get_lock_state_fn=None,
        analytics_session_id=st.session_state.get('analytics_session_id', '')
    )
    
    if submit:
        normalized_email = (email or "").strip().lower()
        login_guard = get_login_guard_state(normalized_email) if normalized_email else {}
        if sso_enforced:
            st.warning("Enterprise policy requires SSO login.")
        elif normalized_email and password:
            if login_guard.get("blocked"):
                remaining_min = max(1, int((int(login_guard.get("remaining_seconds", 0)) + 59) / 60))
                log_action(
                    "anonymous",
                    normalized_email,
                    "login_blocked",
                    {"remaining_minutes": remaining_min, "failed_attempts": int(login_guard.get("failed_attempts", 0))},
                )
                track_product_event(
                    "anonymous",
                    normalized_email,
                    "login_blocked",
                    {"remaining_minutes": remaining_min},
                    role="anonymous",
                    session_id=st.session_state.get("analytics_session_id"),
                )
                st.error(f"❌ Account temporarily locked. Try again in {remaining_min} minute(s).")
            else:
                user = authenticate(normalized_email, password)
                if user:
                    login_user(user)
                    log_action(user.get("id"), user.get("email", ""), "login")
                    track_product_event(
                        user.get("id"),
                        user.get("email", ""),
                        "login_success",
                        {"auth_source": "password"},
                        role=user.get("role"),
                        session_id=st.session_state.get("analytics_session_id"),
                    )
                    st.rerun()
                else:
                    lock_state = get_login_guard_state(normalized_email)
                    failed_attempts = int(lock_state.get("failed_attempts", 0))
                    max_attempts = int(lock_state.get("max_attempts", 5))
                    attempts_left = max(0, max_attempts - failed_attempts)
                    log_action(
                        "anonymous",
                        normalized_email,
                        "login_failed",
                        {"failed_attempts": failed_attempts, "attempts_left": attempts_left},
                    )
                    track_product_event(
                        "anonymous",
                        normalized_email,
                        "login_failed",
                        {"failed_attempts": failed_attempts, "attempts_left": attempts_left},
                        role="anonymous",
                        session_id=st.session_state.get("analytics_session_id"),
                    )
                    if lock_state.get("blocked"):
                        remaining_min = max(1, int((int(lock_state.get("remaining_seconds", 0)) + 59) / 60))
                        st.error(f"❌ Account locked after repeated failures. Try again in {remaining_min} minute(s).")
                    else:
                        st.error(f"❌ البريد الإلكتروني أو كلمة المرور غير صحيحة (remaining attempts: {attempts_left})")
        else:
            st.warning("⚠️ الرجاء إدخال البريد الإلكتروني وكلمة المرور")

    if sso_submit:
        sso_user = authenticate_sso_token(sso_token)
        if sso_user:
            login_user(sso_user)
            log_action(sso_user.get("id"), sso_user.get("email", ""), "sso_login")
            track_product_event(
                sso_user.get("id"),
                sso_user.get("email", ""),
                "sso_login",
                {"auth_source": "sso", "provider": sso_user.get("sso_provider")},
                role=sso_user.get("role"),
                session_id=st.session_state.get("analytics_session_id"),
            )
            st.rerun()
        else:
            st.error("❌ Invalid SSO token or enterprise SSO is not configured correctly.")
    
    st.stop()  # Stop execution here if not authenticated

# ============================================
# AUTHENTICATED USER CONTEXT
# ============================================
current_role = get_current_role()
current_user = st.session_state.get('current_user', {})
user_email = current_user.get("email", "")
if st.session_state.get("settings_loaded_for") != user_email:
    persisted_settings = load_user_settings(user_email)
    saved_api_key = (persisted_settings.get("api_key") or "").strip()
    saved_pack = (persisted_settings.get("domain_pack") or "").strip()
    if saved_api_key:
        st.session_state["api_key"] = saved_api_key
    if saved_pack:
        st.session_state["selected_domain_pack"] = saved_pack
    st.session_state["settings_loaded_for"] = user_email
allowed_pages = get_allowed_pages(current_role, user_email=user_email)
effective_policy = get_effective_access_policy(current_role, user_email=user_email)

# Init Modules
ai_config = AIConfig()
profiler = DataProfiler()
consultant = AIConsultant()
cleaner = DataCleaner()
governance = DataGovernance()
semantic = SemanticLayer()
intelligence = InsightEngine()
corr_engine = CorrelationEngine()
dash_engine = DashboardEngine()
architect = RuleBasedArchitect(semantic_layer=semantic)

# New Feature Modules
comparison_engine = DataComparisonEngine()
logic_auditor = BusinessLogicAuditor()

# Background Training Lab
if 'bg_trainer' not in st.session_state:
    st.session_state['bg_trainer'] = BackgroundTrainer(semantic)
if 'moderator' not in st.session_state:
    st.session_state['moderator'] = ModerationEngine(semantic)

bg_trainer = st.session_state['bg_trainer']
moderator = st.session_state['moderator']

# Get current language
lang = st.session_state.get('language', 'en')

# Initialize API if key exists
if st.session_state['api_key']:
    ai_config.initialize(st.session_state['api_key'])

# ============================================
# TOP NAVIGATION (replaces sidebar navigation)
# ============================================
page_key_map = {
    "data_lab": ("page_pipeline", "caption_pipeline"),
    "logic_engine": ("page_semantic", "caption_semantic"),
    "insights_hub": ("page_dashboard", "caption_dashboard"),
    "forecasting": ("page_forecasting", "caption_forecasting"),
    "research_lab": ("page_research", "caption_research"),
    "settings": ("page_settings", "caption_settings"),
    "command_center": ("page_admin", "caption_admin"),
}

available_page_keys = [page_key for page_key in page_key_map if page_key in allowed_pages]
if not available_page_keys:
    available_page_keys = ["data_lab", "logic_engine", "insights_hub"]

available_pages = [t(page_key_map[key][0], lang) for key in available_page_keys]
available_captions = [t(page_key_map[key][1], lang) for key in available_page_keys]
page_icons = {
    "data_lab": "Data",
    "logic_engine": "Logic",
    "insights_hub": "Insights",
    "forecasting": "Forecast",
    "research_lab": "Research",
    "settings": "Settings",
    "command_center": "Control",
}
safe_user_name = html.escape(str(current_user.get("display_name", "User")))
safe_role_name = html.escape(str((current_role or "user").title()))

if "pending_nav" in st.session_state:
    pending_title = st.session_state.pop("pending_nav")
    if pending_title in available_pages:
        st.session_state["main_nav_key"] = available_page_keys[available_pages.index(pending_title)]

if st.session_state.get("main_nav_key") not in available_page_keys:
    st.session_state["main_nav_key"] = available_page_keys[0]

st.markdown(
    f"""
    <div class="dde-app-topbar">
        <div class="dde-brand-lockup">
            <div class="dde-brand-mark">AI</div>
            <div>
                <div class="dde-brand-title">Data Decision Engine</div>
                <div class="dde-brand-subtitle">Autonomous BI Workspace</div>
            </div>
        </div>
        <div class="dde-user-chip">
            <span>{safe_user_name}</span>
            <strong>{safe_role_name}</strong>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

selected_page_key = st.radio(
    "Navigation",
    available_page_keys,
    format_func=lambda key: f"{page_icons.get(key, key)} - {t(page_key_map[key][0], lang)}",
    horizontal=True,
    key="main_nav_key",
    label_visibility="collapsed",
)
page = t(page_key_map[selected_page_key][0], lang)
page_caption = t(page_key_map[selected_page_key][1], lang)
safe_app_title = html.escape(str(t("app_title", lang)))
safe_app_subtitle = html.escape(str(t("app_subtitle", lang)))
safe_page_caption = html.escape(str(page_caption))

# Main Title — Premium Header
st.markdown(f"""
<div class="dde-page-hero">
    <div>
        <h1>
            {safe_app_title}
        </h1>
        <p>
            {safe_app_subtitle}
        </p>
        <span>{safe_page_caption}</span>
    </div>
    <div class="dde-page-chip">
        <span>{safe_user_name}</span>
        <strong>{safe_role_name}</strong>
    </div>
</div>
""", unsafe_allow_html=True)

# Apply RTL direction for Arabic
if lang == "ar":
    st.markdown("""
    <style>
    .stApp { direction: rtl; }
    .stMarkdown, .stText { text-align: right; }
    </style>
    """, unsafe_allow_html=True)

# Init Chatbot Globally (if data exists)
chatbot_instance = None
if 'cleaned_data' in st.session_state and st.session_state['cleaned_data'] is not None:
     # We keep the chatbot instance in session state to preserve history
     if 'chatbot' not in st.session_state:
         # Need basic logs if available
         logs = st.session_state.get('cleaning_logs', [])
         st.session_state['chatbot'] = create_chatbot(ai_config, st.session_state['cleaned_data'], logs)
     chatbot_instance = st.session_state['chatbot']

# Render Floating AI Nexus (Now with Chatbot)
render_floating_ai_nexus("general", chatbot_instance=chatbot_instance, lang=lang)

# --- Caching Wrappers (speed: TTL 1h to limit memory, avoid redundant reruns) ---
@st.cache_data(show_spinner=False, ttl=3600, max_entries=20)
def run_pipeline_cached(df, mode, impute_strategy, advanced_options=None, lang="en"):
    """Cached wrapper for the expensive cleaning pipeline."""
    temp_cleaner = DataCleaner()
    df_res = temp_cleaner.full_pipeline(df, mode=mode, impute_strategy=impute_strategy, advanced_options=advanced_options, lang=lang)
    logs = temp_cleaner.get_last_cleaning_log()
    ai_insights = temp_cleaner.ai_insights
    memo = getattr(temp_cleaner, 'strategy_memo', "")
    return df_res, logs, ai_insights, memo

@st.cache_data(show_spinner=False, ttl=3600, max_entries=30)
def run_semantic_analysis_cached(df, fingerprint=None):
    """Cached wrapper for semantic analysis (fingerprint in key for correctness)."""
    temp_sem = SemanticLayer()
    return temp_sem.analyze_dataset(df, fingerprint=fingerprint)


def _append_refresh_alert(severity: str, title: str, message: str):
    alerts = st.session_state.get("refresh_alerts", [])
    alerts.insert(
        0,
        {
            "time": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "severity": severity,
            "title": title,
            "message": message,
        },
    )
    st.session_state["refresh_alerts"] = alerts[:50]


def _is_refresh_supported(source_conf: dict | None) -> bool:
    if not source_conf:
        return False
    return source_conf.get("type") in {"Google Drive", "SQL Server", "Web URL"}


def _fetch_latest_source_df(source_conf: dict | None):
    if not source_conf:
        return None

    source_type = source_conf.get("type")
    if source_type == "Google Drive" and source_conf.get("url"):
        return get_connector("Google Drive").fetch_data(source_conf["url"])

    if source_type == "SQL Server":
        return get_connector("SQL Server").fetch_data(
            source_conf.get("server"),
            source_conf.get("db"),
            source_conf.get("query"),
            source_conf.get("user"),
            source_conf.get("pass"),
        )

    if source_type == "Web URL" and source_conf.get("url"):
        return get_connector("Web URL (Scraper)").fetch_data(source_conf["url"])

    return None


def _rebuild_pipeline_for_current_data():
    raw_df = st.session_state.get("raw_data")
    if raw_df is None or raw_df.empty:
        return False

    mode = st.session_state.get("config_mode", "Advanced")
    impute = st.session_state.get("config_impute", "Smart")
    opts = st.session_state.get("config_adv_opts", {})

    df_clean, logs, ai_insights, memo = run_pipeline_cached(
        raw_df,
        mode,
        impute,
        advanced_options=opts,
        lang=lang,
    )

    st.session_state["cleaned_data"] = df_clean
    st.session_state["cleaning_logs"] = logs
    st.session_state["ai_insights"] = ai_insights
    st.session_state["strategy_memo"] = memo
    if df_clean is not None and not df_clean.empty:
        _start_perf_extract_async(df_clean, st.session_state.get("file_fingerprint"), force=False)
    return True


def _synchronize_from_source(trigger: str = "manual", show_feedback: bool = True):
    source_conf = st.session_state.get("data_source_config")
    if not _is_refresh_supported(source_conf):
        return False, "Source type does not support automatic refresh."

    previous_raw = st.session_state.get("raw_data")
    try:
        new_df = _fetch_latest_source_df(source_conf)
    except Exception as e:
        _append_refresh_alert("error", "Refresh failed", str(e))
        return False, str(e)

    if new_df is None or new_df.empty:
        _append_refresh_alert("critical", "Refresh returned empty data", "Latest sync returned no rows.")
        return False, "Latest sync returned no rows."

    if len(new_df) > MAX_ROWS or len(new_df.columns) > MAX_COLUMNS:
        msg = "Refreshed data exceeded platform limits."
        _append_refresh_alert("error", "Refresh blocked by limits", msg)
        return False, msg

    st.session_state["raw_data"] = new_df
    st.session_state["raw_data_backup"] = new_df.copy()
    st.session_state["file_fingerprint"] = intelligence.generate_file_fingerprint(new_df)

    _rebuild_pipeline_for_current_data()

    sched = st.session_state.get("refresh_schedule", {})
    row_thr = float(sched.get("row_change_alert_pct", 25.0))
    null_thr = float(sched.get("null_change_alert_pct", 10.0))
    alerts = detect_refresh_alerts(previous_raw, new_df, row_change_alert_pct=row_thr, null_change_alert_pct=null_thr)
    for item in alerts:
        _append_refresh_alert(item.get("severity", "warning"), item.get("title", "Refresh alert"), item.get("message", ""))
        if show_feedback:
            st.toast(f"⚠️ {item.get('title')}")

    now_iso = datetime.utcnow().isoformat()
    sched["last_run"] = now_iso
    interval = max(1, int(sched.get("interval_minutes", 30)))
    sched["next_run"] = (datetime.utcnow() + timedelta(minutes=interval)).isoformat()
    st.session_state["refresh_schedule"] = sched

    log_action(
        current_user.get("id"),
        current_user.get("email", ""),
        "scheduled_refresh" if trigger == "scheduled" else "manual_refresh",
        {"rows": len(new_df), "source_type": source_conf.get("type")},
    )
    track_product_event(
        current_user.get("id"),
        current_user.get("email", ""),
        "source_synced",
        {
            "trigger": trigger,
            "rows": int(len(new_df)),
            "source_type": source_conf.get("type"),
        },
        role=current_role,
        session_id=st.session_state.get("analytics_session_id"),
    )
    return True, f"Synchronized {len(new_df):,} rows."


def _maybe_run_scheduled_refresh():
    sched = st.session_state.get("refresh_schedule", {})
    if not sched.get("enabled"):
        return

    source_conf = st.session_state.get("data_source_config")
    if not _is_refresh_supported(source_conf):
        return

    now = datetime.utcnow()
    next_run_raw = sched.get("next_run")
    if not next_run_raw:
        interval = max(1, int(sched.get("interval_minutes", 30)))
        sched["next_run"] = (now + timedelta(minutes=interval)).isoformat()
        st.session_state["refresh_schedule"] = sched
        return

    try:
        next_run_dt = datetime.fromisoformat(next_run_raw)
    except Exception:
        next_run_dt = now

    if now >= next_run_dt:
        ok, msg = _synchronize_from_source(trigger="scheduled", show_feedback=False)
        if ok:
            st.toast("✅ Scheduled refresh completed.")
        else:
            _append_refresh_alert("error", "Scheduled refresh failed", msg)
            st.toast("❌ Scheduled refresh failed.")


def _build_perf_cache_key(df: pd.DataFrame, fingerprint: str | None) -> dict:
    """Stable cache key for optimized extracts."""
    return {
        "fingerprint": fingerprint or "unknown",
        "rows": int(len(df)) if df is not None else 0,
        "cols": int(len(df.columns)) if df is not None else 0,
    }


def _poll_perf_extract_job():
    """Collect async optimized extract results when ready."""
    future = st.session_state.get("perf_extract_future")
    if not future or not future.done():
        return

    try:
        extract_df, meta = future.result()
        st.session_state["perf_extract_df"] = extract_df
        st.session_state["perf_extract_meta"] = meta or {}
        st.session_state["perf_extract_status"] = "ready"
        cache_key = st.session_state.get("perf_extract_cache_key")
        if cache_key:
            try:
                cache.set("perf_extract", cache_key, {"df": extract_df, "meta": meta}, ttl_seconds=3600)
            except Exception:
                pass
    except Exception as e:
        st.session_state["perf_extract_status"] = "failed"
        st.session_state["perf_extract_meta"] = {"error": str(e)}
    finally:
        st.session_state["perf_extract_future"] = None


def _start_perf_extract_async(df: pd.DataFrame, fingerprint: str | None, force: bool = False):
    """Build a pre-aggregated dashboard extract in background thread."""
    if df is None or df.empty:
        return

    summary = summarize_dataset(df)
    if summary["tier"] != "large" and not force:
        st.session_state["perf_extract_status"] = "not_needed"
        st.session_state["perf_extract_df"] = None
        st.session_state["perf_extract_meta"] = {}
        st.session_state["perf_extract_cache_key"] = None
        return

    cache_key = _build_perf_cache_key(df, fingerprint)
    if not force and st.session_state.get("perf_extract_cache_key") == cache_key:
        current_status = st.session_state.get("perf_extract_status")
        if current_status in {"running", "ready"}:
            return

    if not force:
        try:
            cached_payload = cache.get("perf_extract", cache_key)
            if cached_payload:
                st.session_state["perf_extract_df"] = cached_payload.get("df")
                st.session_state["perf_extract_meta"] = cached_payload.get("meta", {})
                st.session_state["perf_extract_status"] = "ready"
                st.session_state["perf_extract_cache_key"] = cache_key
                return
        except Exception:
            pass

    executor = st.session_state.get("perf_executor")
    if executor is None:
        executor = ThreadPoolExecutor(max_workers=1)
        st.session_state["perf_executor"] = executor

    st.session_state["perf_extract_future"] = executor.submit(build_preaggregated_extract, df)
    st.session_state["perf_extract_status"] = "running"
    st.session_state["perf_extract_cache_key"] = cache_key
    st.session_state["perf_extract_meta"] = {}

    try:
        job_queue.submit_job(
            name="build_perf_extract",
            job_type="transform",
            priority=3,
            metadata={"rows": int(len(df)), "fingerprint": fingerprint or "unknown"},
        )
    except Exception:
        pass


def _get_dashboard_render_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return optimized extract when available for large datasets;
    fallback to original dataframe.
    """
    if df is None or df.empty:
        return df
    summary = summarize_dataset(df)
    if summary["tier"] != "large":
        return df
    status = st.session_state.get("perf_extract_status")
    if status == "ready" and st.session_state.get("perf_extract_df") is not None:
        return st.session_state["perf_extract_df"]
    return df


def _collect_platform_health_snapshot() -> dict:
    """Collect unified platform health snapshot."""
    snapshot: dict = {
        "timestamp": datetime.utcnow().isoformat(),
        "system_metrics": {},
        "system_summary": {},
        "health_checks": {},
        "cache": {},
        "queue_status": {},
        "queue_stats": {},
        "refresh": {},
        "performance": {},
        "api": {},
    }

    try:
        snapshot["system_metrics"] = system_metrics.collect_metrics()
        snapshot["system_summary"] = system_metrics.get_summary()
    except Exception as e:
        snapshot["system_metrics"] = {"error": str(e)}

    try:
        snapshot["health_checks"] = health_checker.run_all_checks()
    except Exception as e:
        snapshot["health_checks"] = {"error": str(e)}

    try:
        snapshot["cache"] = cache.get_stats()
    except Exception as e:
        snapshot["cache"] = {"error": str(e)}

    try:
        snapshot["queue_status"] = job_queue.get_queue_status()
        snapshot["queue_stats"] = job_queue.get_job_stats(hours=24)
    except Exception as e:
        snapshot["queue_status"] = {"error": str(e)}

    sched = st.session_state.get("refresh_schedule", {})
    snapshot["refresh"] = {
        "enabled": bool(sched.get("enabled")),
        "last_run": sched.get("last_run"),
        "next_run": sched.get("next_run"),
        "alerts_count": len(st.session_state.get("refresh_alerts", [])),
    }
    snapshot["performance"] = {
        "status": st.session_state.get("perf_extract_status", "idle"),
        "meta": st.session_state.get("perf_extract_meta", {}),
    }

    api_enabled = os.environ.get("DDE_API_ENABLED", "false").lower() == "true"
    snapshot["api"] = {
        "enabled": api_enabled,
        "port": os.environ.get("DDE_API_PORT", "8000"),
        "status": "configured" if api_enabled else "disabled",
    }
    return snapshot

_poll_perf_extract_job()
if st.session_state.get("cleaned_data") is not None:
    _start_perf_extract_async(
        st.session_state.get("cleaned_data"),
        st.session_state.get("file_fingerprint"),
        force=False,
    )

# Top control center
with st.expander("Control Center", expanded=False):
    # Premium Branded Header
    st.markdown("""
    <div class="dde-control-card">
        <div class="dde-mini-mark">DDE</div>
        <div>
            <div class="dde-mini-title">DDE V2</div>
            <div class="dde-mini-subtitle">Workspace controls</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Language Selector
    st.subheader(t("language", lang))
    lang_options = list(LANGUAGES.keys())
    lang_labels = list(LANGUAGES.values())
    current_lang_idx = lang_options.index(lang) if lang in lang_options else 0
    
    selected_lang_label = st.selectbox(
        t("language", lang),
        lang_labels,
        index=current_lang_idx,
        label_visibility="collapsed"
    )
    selected_lang = lang_options[lang_labels.index(selected_lang_label)]
    
    st.write("---")
    theme_options = {"dark": "Dark glow", "light": "Light clarity"}
    selected_theme = st.radio(
        "Theme",
        options=list(theme_options.keys()),
        format_func=lambda key: theme_options[key],
        index=list(theme_options.keys()).index(st.session_state.get("theme", "dark")),
        horizontal=True,
        key="theme_mode_selector",
        label_visibility="collapsed",
    )
    
    if selected_lang != st.session_state['language']:
        st.session_state['language'] = selected_lang
        st.rerun()
    if selected_theme and selected_theme != st.session_state.get("theme"):
        st.session_state["theme"] = selected_theme
        st.rerun()

    # --- Startup Checks ---
    startup_report = run_startup_checks(project_root=os.getcwd())
    startup_summary = startup_report.get("summary", {})
    if startup_summary.get("fail", 0) > 0:
        st.error(f"Startup checks: {startup_summary.get('fail', 0)} failure(s) detected.")
    elif startup_summary.get("warn", 0) > 0:
        st.warning(f"Startup checks: {startup_summary.get('warn', 0)} warning(s).")
    else:
        st.success("Startup checks: all critical dependencies are ready.")
    with st.expander("Startup Checks", expanded=startup_report.get("has_failures", False)):
        c_ok, c_warn, c_fail = st.columns(3)
        c_ok.metric("Pass", startup_summary.get("pass", 0))
        c_warn.metric("Warn", startup_summary.get("warn", 0))
        c_fail.metric("Fail", startup_summary.get("fail", 0))
        status_icon = {"pass": "✅", "warn": "⚠️", "fail": "❌"}
        for check in startup_report.get("checks", []):
            icon = status_icon.get(check.get("status", ""), "•")
            st.caption(f"{icon} {check.get('name')}: {check.get('details')}")

    # --- Quick Onboarding ---
    onboarding = summarize_onboarding_status(st.session_state)
    with st.expander("Quick Onboarding (10 min)", expanded=onboarding["progress_pct"] < 100):
        st.progress(onboarding["progress_pct"] / 100.0)
        st.caption(f"Progress: {onboarding['progress_pct']}%")
        st.caption(f"Next: {onboarding['next_step']}")
        for step in onboarding["steps"]:
            marker = "DONE" if step["done"] else "TODO"
            st.caption(f"[{marker}] {step['label']}")

        c_on1, c_on2 = st.columns(2)
        if c_on1.button("Run Smart Setup", key="quick_setup_btn", use_container_width=True):
            if st.session_state.get("raw_data") is None:
                st.warning("Load data or apply an industry template first.")
            else:
                st.session_state["config_mode"] = "Advanced"
                st.session_state["config_impute"] = "Smart"
                st.session_state["config_adv_opts"] = {
                    "iterative_imputation": True,
                    "outlier_removal": False,
                    "harmonization": True,
                    "synthetic_data": False,
                }
                with st.spinner("Running Smart Setup..."):
                    if _rebuild_pipeline_for_current_data():
                        track_product_event(
                            current_user.get("id"),
                            current_user.get("email", ""),
                            "smart_setup_run",
                            {"mode": "advanced", "impute": "smart"},
                            role=current_role,
                            session_id=st.session_state.get("analytics_session_id"),
                        )
                        st.success("Smart setup completed successfully.")
                        st.toast("First insights are ready.")
                    else:
                        st.error("Could not complete setup. Check your dataset.")

        if c_on2.button("Go to Insights", key="quick_go_insights_btn", use_container_width=True):
            if st.session_state.get("cleaned_data") is not None:
                st.session_state["chatbot_pending_nav_key"] = "insights_hub"
                st.rerun()
            else:
                st.warning("Run Smart Setup first.")

    # --- Unified Refresh Control ---
    if st.button("Sync Data Now", key="sync_data_now_btn"):
        st.cache_data.clear()
        try:
            source_conf = st.session_state.get("data_source_config")
            with st.spinner("Syncing latest data and rebuilding pipeline..."):
                if _is_refresh_supported(source_conf):
                    ok, msg = _synchronize_from_source(trigger="manual", show_feedback=True)
                    if ok:
                        st.toast("Data refreshed from source.")
                    else:
                        st.error(msg)
                else:
                    if _rebuild_pipeline_for_current_data():
                        st.toast("Pipeline rebuilt from current data.")
                    else:
                        st.warning("No data available to refresh.")
        except Exception as e:
            st.error(t("error_refresh_failed", lang))
            handle_error(e, "refresh_failed")
        st.rerun()

    # --- Scheduled Refresh & Alerts ---
    with st.expander("Scheduled Refresh & Alerts", expanded=False):
        source_conf = st.session_state.get("data_source_config")
        source_label = source_conf.get("type") if source_conf else "Not configured"
        st.caption(f"Source: {source_label}")

        refresh_supported = _is_refresh_supported(source_conf)
        if not refresh_supported:
            st.info("Auto refresh supports Google Drive, SQL Server, and Web URL sources.")

        sched = st.session_state.get("refresh_schedule", {})
        interval_options = [5, 10, 15, 30, 60, 120, 240]
        current_interval = int(sched.get("interval_minutes", 30))
        if current_interval not in interval_options:
            current_interval = 30

        sched_enabled = st.checkbox(
            "Enable scheduled refresh",
            value=bool(sched.get("enabled", False)),
            disabled=not refresh_supported,
            key="sched_enabled",
        )
        interval_minutes = st.select_slider(
            "Interval (minutes)",
            options=interval_options,
            value=current_interval,
            key="sched_interval_minutes",
        )
        row_alert_pct = st.slider(
            "Row-change alert threshold (%)",
            min_value=5,
            max_value=200,
            value=int(float(sched.get("row_change_alert_pct", 25.0))),
            key="sched_row_threshold",
        )
        null_alert_pct = st.slider(
            "Null-rate increase alert (%)",
            min_value=1,
            max_value=50,
            value=int(float(sched.get("null_change_alert_pct", 10.0))),
            key="sched_null_threshold",
        )

        c_sched1, c_sched2 = st.columns(2)
        if c_sched1.button("Save Schedule", key="save_schedule_btn", use_container_width=True):
            st.session_state["refresh_schedule"] = {
                "enabled": bool(sched_enabled and refresh_supported),
                "interval_minutes": int(interval_minutes),
                "row_change_alert_pct": float(row_alert_pct),
                "null_change_alert_pct": float(null_alert_pct),
                "last_run": sched.get("last_run"),
                "next_run": (datetime.utcnow() + timedelta(minutes=int(interval_minutes))).isoformat()
                if (sched_enabled and refresh_supported)
                else None,
            }
            st.success("Schedule saved.")

        if c_sched2.button("Run Now", key="run_schedule_now_btn", use_container_width=True, disabled=not refresh_supported):
            with st.spinner("Running refresh now..."):
                ok, msg = _synchronize_from_source(trigger="manual", show_feedback=True)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

        sched_state = st.session_state.get("refresh_schedule", {})
        if sched_state.get("last_run"):
            st.caption(f"Last run: {sched_state['last_run']}")
        if sched_state.get("next_run") and sched_state.get("enabled"):
            st.caption(f"Next run: {sched_state['next_run']}")

        alerts = st.session_state.get("refresh_alerts", [])
        if alerts:
            st.markdown("**Recent alerts**")
            for item in alerts[:5]:
                st.caption(f"[{item.get('severity', 'warning').upper()}] {item.get('time')} - {item.get('title')}")

    sched_state = st.session_state.get("refresh_schedule", {})
    if sched_state.get("enabled") and _is_refresh_supported(st.session_state.get("data_source_config")):
        auto_reload_ms = max(30000, int(sched_state.get("interval_minutes", 30) * 60 * 1000))
        components.html(
            f"""
            <script>
                setTimeout(function() {{
                    try {{
                        window.parent.location.reload();
                    }} catch (e) {{
                        window.location.reload();
                    }}
                }}, {auto_reload_ms});
            </script>
            """,
            height=0,
        )

    # --- Performance Hub (Large Data Optimization) ---
    with st.expander("Performance Hub", expanded=False):
        perf_df = st.session_state.get("cleaned_data")
        if perf_df is None:
            perf_df = st.session_state.get("raw_data")

        if perf_df is None or perf_df.empty:
            st.info("Load a dataset to activate performance optimization.")
        else:
            perf_summary = summarize_dataset(perf_df)
            c_p1, c_p2 = st.columns(2)
            c_p1.metric("Rows", f"{perf_summary['rows']:,}")
            c_p2.metric("Memory", f"{perf_summary['memory_mb']:.1f} MB")
            st.caption(
                f"Tier: {perf_summary['tier'].upper()} | "
                f"Numeric: {perf_summary['numeric_columns']} | "
                f"Categorical: {perf_summary['categorical_columns']}"
            )

            perf_status = st.session_state.get("perf_extract_status", "idle")
            if perf_status == "running":
                st.info("Optimized extract is building in background...")
            elif perf_status == "ready":
                meta = st.session_state.get("perf_extract_meta", {})
                st.success(
                    "Optimized extract ready "
                    f"({meta.get('strategy', 'unknown')} | "
                    f"{meta.get('extract_rows', 0):,} rows)."
                )
            elif perf_status == "failed":
                st.error(st.session_state.get("perf_extract_meta", {}).get("error", "Extract build failed."))

            if perf_summary["tier"] == "large":
                if st.button("Build Optimized Extract", key="build_perf_extract_btn", use_container_width=True):
                    _start_perf_extract_async(
                        perf_df,
                        st.session_state.get("file_fingerprint"),
                        force=True,
                    )
                    st.rerun()
            else:
                st.caption("Current dataset is not large enough to require optimization.")

    # --- Domain Pack Selection ---
    st.subheader("Domain Pack")
    pack_options = get_pack_options()
    current_pack = st.session_state.get("selected_domain_pack", "generic")
    if current_pack not in pack_options:
        current_pack = "generic"

    selected_pack = st.selectbox(
        "Select pack",
        options=pack_options,
        index=pack_options.index(current_pack),
        format_func=lambda pack_id: get_pack_title(pack_id),
        key="sidebar_domain_pack",
    )
    st.session_state["selected_domain_pack"] = selected_pack
    st.caption(get_pack_description(selected_pack))

    st.divider()
    
    st.caption("Navigation moved to the top of the page for a cleaner workspace.")
    st.divider()
    
    # --- User & Logout Section ---
    st.markdown(f"""
    <div class="dde-account-panel">
        <div class="dde-account-name">{safe_user_name}</div>
        <div class="dde-account-meta">{safe_role_name} · {html.escape(str(get_role_description(current_role)))}</div>
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("Logout", use_container_width=True):
        logout_user()
        st.rerun()
    
    st.divider()
    
    # API Input
    # API Input Hidden (Managed internally)
    # api_input = st.text_input(t("api_key", lang), type="password", value=st.session_state['api_key'], help="Perplexity/OpenAI/Gemini Key")
    # if api_input != st.session_state['api_key']:
    #     st.session_state['api_key'] = api_input
    #     ai_config.initialize(api_input)
    #     st.rerun()

    # --- Background Analysis Status ---
    # --- Background Analysis Status (Hidden) ---
    # f_print = st.session_state.get('file_fingerprint')
    # if f_print and f_print not in semantic.knowledge_base.get("auto_trained_files", []):
    #     st.info("🧠 AI Assistant: Analyzing dataset patterns in background...")
    # elif f_print:
    #     st.success("✅ AI Analysis Ready")

    # ============================================
    # PROJECT MANAGEMENT SECTION
    # ============================================
    st.subheader("Projects")
    
    user_email = current_user.get('email', 'guest@platform.com')
    
    # Initialize project manager in session state
    if 'project_manager' not in st.session_state:
        st.session_state['project_manager'] = ProjectManager(user_email)
    
    pm = st.session_state['project_manager']
    
    # Get recent projects
    recent_projects = pm.list_projects()
    
    # Project selector
    if recent_projects:
        project_names = ["➕ New Project"] + [f"📊 {p['name']}" for p in recent_projects]
        selected_idx = st.selectbox(
            "Select Project",
            range(len(project_names)),
            format_func=lambda x: project_names[x],
            key="project_selector",
            label_visibility="collapsed"
        )
        
        if selected_idx > 0:
            # Load existing project
            selected_project = recent_projects[selected_idx - 1]
            if pm.current_project_id != selected_project['id']:
                pm.load(selected_project['id'])
                st.toast(f"📂 Loaded: {selected_project['name']}")
        else:
            pm.current_project_id = None
    
    # New project creation
    with st.expander("➕ Create New Project", expanded=not recent_projects):
        new_project_name = st.text_input("Project Name", placeholder="My Analysis Project", key="new_project_name")
        if st.button("🚀 Create Project", use_container_width=True):
            if new_project_name.strip():
                project_id = pm.create(new_project_name.strip())
                st.toast(f"✅ Created: {new_project_name}")
                st.rerun()
            else:
                st.warning("Please enter a project name")
    
    # Save current project button
    if pm.current_project_id and st.session_state.get('cleaned_data') is not None:
        if st.button("💾 Save Project", use_container_width=True):
            df = st.session_state['cleaned_data']
            pm.save({
                "data_summary": {
                    "rows": len(df),
                    "columns": len(df.columns),
                    "column_names": df.columns.tolist()
                },
                "chart_titles": st.session_state.get('custom_chart_titles', {}),
                "settings": {
                    "language": lang,
                    "theme": st.session_state.get('theme', 'dark')
                }
            })
            log_action(current_user.get("id"), current_user.get("email", ""), "project_save", {"project_id": pm.current_project_id})
            track_product_event(
                current_user.get("id"),
                current_user.get("email", ""),
                "project_save",
                {"project_id": pm.current_project_id},
                role=current_role,
                session_id=st.session_state.get("analytics_session_id"),
            )
            st.toast("💾 Project saved!")

    # Backup / Restore projects
    with st.expander("📤 Backup & Restore", expanded=False):
        export_data = pm.export_all_as_json()
        st.download_button(
            label="📥 Export all projects (JSON)",
            data=export_data,
            file_name=f"dde_projects_{user_email.replace('@', '_')[:20]}.json",
            mime="application/json",
            use_container_width=True,
            key="export_projects_btn"
        )
        import_file = st.file_uploader("Import backup", type=["json"], key="import_projects_file", label_visibility="collapsed")
        if import_file:
            merge = st.checkbox("Merge with existing (don't replace)", value=False, key="import_merge")
            if st.button("Restore from file", use_container_width=True, key="import_restore_btn"):
                ok, msg = pm.import_from_json(import_file.getvalue().decode("utf-8"), merge=merge)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    st.divider()
    
    # Upload / Data Source
    st.subheader(t("data_source", lang))
    
    # Source Type Selector
    source_options = ["🏭 Industry Template", "📂 File Upload", "☁️ Google Drive", "🛢️ SQL Server"]
    if current_role in ['student', 'tech_engineer', 'analyst']:
        source_options += ["🌐 Web (Scraper)", "📄 PDF Table"]
    
    last_source = st.session_state.get("last_data_source_type", source_options[0])
    default_idx = source_options.index(last_source) if last_source in source_options else 0
    source_type = st.radio("Source Type", source_options, index=default_idx, label_visibility="collapsed")
    st.session_state["last_data_source_type"] = source_type
    
    raw_df = None
    
    if "🏭" in source_type:
        templates = get_industry_templates()
        template_keys = list(templates.keys())
        default_template = st.session_state.get("template_selected", template_keys[0])
        if default_template not in template_keys:
            default_template = template_keys[0]

        template_key = st.selectbox(
            "Template",
            template_keys,
            index=template_keys.index(default_template),
            format_func=lambda k: templates[k]["label"],
            key="template_selector",
        )
        st.session_state["template_selected"] = template_key
        st.caption(templates[template_key]["summary"])

        template_rows = st.select_slider(
            "Starter rows",
            options=[100, 250, 500, 1000, 2000],
            value=500,
            key="template_rows_selector",
        )

        c_tpl1, c_tpl2 = st.columns(2)
        if c_tpl1.button("Load Template Data", key="load_template_btn", use_container_width=True):
            raw_df = generate_template_dataset(template_key, rows=int(template_rows), seed=42)
            st.session_state["data_source_config"] = {
                "type": "Template",
                "template": template_key,
                "rows": int(template_rows),
            }
            st.session_state["ai_blueprint"] = build_template_blueprint(raw_df, template_key)
            st.session_state["data_domain"] = {
                "domain": templates[template_key]["domain"],
                "subdomain": templates[template_key]["label"],
                "confidence": 95,
            }
            st.session_state["selected_domain_pack"] = resolve_pack_from_domain(st.session_state["data_domain"])
            track_product_event(
                current_user.get("id"),
                current_user.get("email", ""),
                "template_loaded",
                {"template": template_key, "rows": int(template_rows)},
                role=current_role,
                session_id=st.session_state.get("analytics_session_id"),
            )
            st.success(f"Loaded {len(raw_df)} rows from {templates[template_key]['label']}.")

        if c_tpl2.button("Apply Template to Current Data", key="apply_template_to_data_btn", use_container_width=True):
            base_df = st.session_state.get("cleaned_data")
            if base_df is None:
                base_df = st.session_state.get("raw_data")
            if base_df is None or base_df.empty:
                st.warning("Load data first, then apply template.")
            else:
                st.session_state["ai_blueprint"] = build_template_blueprint(base_df, template_key)
                st.session_state["data_domain"] = {
                    "domain": templates[template_key]["domain"],
                    "subdomain": templates[template_key]["label"],
                    "confidence": 90,
                }
                st.session_state["selected_domain_pack"] = resolve_pack_from_domain(st.session_state["data_domain"])
                track_product_event(
                    current_user.get("id"),
                    current_user.get("email", ""),
                    "template_applied",
                    {"template": template_key, "rows": int(len(base_df))},
                    role=current_role,
                    session_id=st.session_state.get("analytics_session_id"),
                )
                st.success("Template applied to current dataset.")

    elif "📂" in source_type:
        st.session_state['data_source_config'] = {"type": "File"}
        uploaded_file = st.file_uploader(t("upload_file", lang), type=['csv', 'xlsx', 'xls', 'parquet', 'json', 'tsv', 'txt'])
        
        if uploaded_file:
            # File size limit (speed & stability)
            if getattr(uploaded_file, 'size', 0) > MAX_FILE_BYTES:
                max_mb = MAX_FILE_BYTES // (1024 * 1024)
                st.error(t("error_file_too_large", lang, max_mb=max_mb))
            else:
                try:
                    file_ext = uploaded_file.name.split('.')[-1].lower() if '.' in uploaded_file.name else ''
                    
                    if file_ext == 'parquet':
                        raw_df = pd.read_parquet(uploaded_file)
                    elif file_ext == 'json':
                        raw_df = pd.read_json(uploaded_file)
                    elif file_ext in ['xls', 'xlsx']:
                        raw_df = pd.read_excel(uploaded_file)
                    elif file_ext == 'pdf':
                        connector = get_connector("PDF Document")
                        raw_df = connector.fetch_data(uploaded_file)
                    elif file_ext in ['tsv', 'txt']:
                        try:
                            raw_df = pd.read_csv(uploaded_file, sep='\t')
                        except Exception:
                            uploaded_file.seek(0)
                            raw_df = pd.read_csv(uploaded_file, sep=None, engine='python')
                    else:
                        try:
                            uploaded_file.seek(0)
                            raw_df = pd.read_csv(uploaded_file)
                        except Exception as e:
                            st.error(t("error_upload_error", lang))
                            handle_error(e, "upload_error")
                            raw_df = pd.DataFrame()
                except Exception as e:
                    st.error(t("error_upload_error", lang))
                    handle_error(e, "upload_error")

    elif "☁️" in source_type:
        g_url = st.text_input("Google Drive Link (Public/Shared)", help="Paste the 'Anyone with the link' URL here.")
        if st.button("📥 Load from Drive"):
            if g_url:
                if not validate_url_basic(g_url):
                    st.error(t("error_url_invalid", lang))
                else:
                    try:
                        connector = get_connector("Google Drive")
                        with st.spinner("Downloading from Google Drive..."):
                            raw_df = connector.fetch_data(g_url)
                        if raw_df is not None:
                            st.session_state['data_source_config'] = {"type": "Google Drive", "url": g_url}
                            st.success("✅ Downloaded Successfully!")
                        else:
                            st.error("Failed to download or parse file.")
                    except Exception as e:
                        st.error(t("error_refresh_failed", lang))
                        handle_error(e, "refresh_failed")
            else:
                st.warning("Enter a Google Drive link.")

    elif "🌐" in source_type:
        web_url = st.text_input("Enter Website URL", placeholder="https://en.wikipedia.org/wiki/List_of_countries_by_GDP")
        if st.button("🕸️ Scrape Data"):
            if web_url:
                if not validate_url_basic(web_url):
                    st.error(t("error_url_invalid", lang))
                else:
                    try:
                        connector = get_connector("Web URL (Scraper)")
                        raw_df = connector.fetch_data(web_url)
                        if raw_df is not None:
                            st.session_state['data_source_config'] = {"type": "Web URL", "url": web_url}
                            st.success("✅ Web Data Captured!")
                    except Exception as e:
                        st.error(t("error_refresh_failed", lang))
                        handle_error(e, "refresh_failed")
            else:
                st.warning("Enter a website URL.")

    elif "📄" in source_type:
        st.info("Upload a PDF to extract tables automatically.")
        pdf_file = st.file_uploader("Choose a PDF file", type=['pdf'])
        if pdf_file:
            connector = get_connector("PDF Document")
            raw_df = connector.fetch_data(pdf_file)
            if raw_df is not None:
                st.session_state['data_source_config'] = {"type": "PDF", "file": pdf_file.name}
                st.success("✅ PDF Tables Extracted!")

    elif "🛢️" in source_type:
        st.caption("Connect to MS SQL Server")
        s_server = st.text_input("Server", placeholder="localhost or IP")
        s_db = st.text_input("Database Name")
        s_query = st.text_area("SQL Query", value="SELECT * FROM Sales_Table", height=100)
        c1, c2 = st.columns(2)
        s_user = c1.text_input("Username (Optional)")
        s_pass = c2.text_input("Password (Optional)", type="password")
        
        if st.button("🔌 Connect & Query"):
            if s_server and s_db and s_query:
                if not validate_sql_single_statement(s_query):
                    st.error(t("error_sql_invalid", lang))
                else:
                    try:
                        connector = get_connector("SQL Server")
                        raw_df = connector.fetch_data(s_server, s_db, s_query, s_user, s_pass)
                        if raw_df is not None:
                            st.session_state['data_source_config'] = {
                                "type": "SQL Server",
                                "server": s_server,
                                "db": s_db,
                                "query": s_query,
                                "user": s_user,
                                "pass": s_pass
                            }
                            st.success(f"✅ Loaded {len(raw_df)} rows from SQL.")
                    except Exception as e:
                        st.error(t("error_refresh_failed", lang))
                        handle_error(e, "refresh_failed")
            else:
                st.warning("Fill server, database, and query.")

    # Universal Processing for Valid raw_df (with row/column limits for speed)
    if raw_df is not None and not raw_df.empty:
        if len(raw_df) > MAX_ROWS:
            st.error(t("error_too_many_rows", lang, max_rows=MAX_ROWS))
        elif len(raw_df.columns) > MAX_COLUMNS:
            st.error(t("error_too_many_columns", lang, max_cols=MAX_COLUMNS))
        else:
            st.session_state['raw_data'] = raw_df
            source_conf = st.session_state.get("data_source_config", {})
            source_type = source_conf.get("type", "unknown")
            # Keep a generic ingestion event for funneling across all source types.
            event_name = "data_loaded"
            track_product_event(
                current_user.get("id"),
                current_user.get("email", ""),
                event_name,
                {
                    "rows": int(len(raw_df)),
                    "columns": int(len(raw_df.columns)),
                    "source_type": source_type,
                },
                role=current_role,
                session_id=st.session_state.get("analytics_session_id"),
            )

            # Generate Fingerprint
            st.session_state['file_fingerprint'] = intelligence.generate_file_fingerprint(raw_df)

            # Preview in Sidebar
            with st.expander("📄 Data Preview", expanded=True):
                st.dataframe(raw_df.head(5), height=150, use_container_width=True)
                st.caption(f"Shape: {raw_df.shape}")

            # Trigger Background Training
            train_df = st.session_state['cleaned_data'] if st.session_state.get('cleaned_data') is not None else raw_df
            f_print = st.session_state.get('file_fingerprint')
            auto_trained_list = semantic.knowledge_base.get("auto_trained_files", [])

            if f_print and f_print not in auto_trained_list and train_df is not None:
                task_id = bg_trainer.start_training(train_df, ai_config, name="External Data")
                st.session_state['last_training_id'] = task_id

            # --- ULTRA-AUTONOMOUS TRIGGER (Manager/Employee) ---
            if current_role in ['manager', 'employee']:
                last_processed = st.session_state.get('last_auto_clean_fingerprint')
                if f_print and f_print != last_processed:
                    with st.spinner(f"🚀 Ultra-Autonomous Mode: Securing & Optimizing Data ({current_role.title()})..."):
                        cleaned_df = cleaner.full_pipeline(
                            raw_df.copy(),
                            role=current_role,
                            lang=lang
                        )
                        if cleaned_df is not None:
                            st.session_state['cleaned_data'] = cleaned_df
                            st.session_state['last_auto_clean_fingerprint'] = f_print
                            st.session_state['file_approved'] = True
                            try:
                                st.session_state['cleaning_logs'] = cleaner.get_last_cleaning_log()
                            except Exception:
                                pass
                            target_page = t("page_dashboard", lang)
                            if target_page in available_pages:
                                st.session_state['pending_nav'] = target_page
                                st.rerun()

_maybe_run_scheduled_refresh()

# Demo Mode
if st.toggle(t("demo_mode", lang)):
    if 'raw_data' not in st.session_state or st.session_state.get('source') != 'demo':
        from modules.demo import generate_demo_data
        st.session_state['raw_data'] = generate_demo_data()
        st.session_state['raw_data_backup'] = st.session_state['raw_data'].copy()
        st.session_state['source'] = 'demo'
        st.info(t("demo_loaded", lang))

# --- Conversational action from chatbot (navigate to page) ---
if st.session_state.get("chatbot_pending_nav_key"):
    pk = st.session_state.pop("chatbot_pending_nav_key")
    if pk in page_key_map:
        st.session_state["pending_nav"] = t(page_key_map[pk][0], lang)
        st.rerun()

# --- Next Best Action (suggestion card context) ---
current_page_key = available_page_keys[available_pages.index(page)] if (page in available_pages and available_page_keys) else "data_lab"
if st.session_state.get("last_tracked_page") != current_page_key:
    track_product_event(
        current_user.get("id"),
        current_user.get("email", ""),
        "page_view",
        {"page": current_page_key, "page_title": page},
        role=current_role,
        session_id=st.session_state.get("analytics_session_id"),
    )
    if current_page_key == "insights_hub":
        track_product_event(
            current_user.get("id"),
            current_user.get("email", ""),
            "dashboard_view",
            {"page": current_page_key},
            role=current_role,
            session_id=st.session_state.get("analytics_session_id"),
        )
    st.session_state["last_tracked_page"] = current_page_key

next_action = get_next_best_action(
    current_page_key,
    st.session_state.get("cleaned_data") is not None,
    st.session_state.get("ai_blueprint") is not None,
    st.session_state.get("file_approved", False),
    current_role,
    lang,
)

def _render_next_best_action(suggestion, page_key_map, available_pages, lang):
    if not suggestion:
        return
    with st.container(border=True):
        st.caption("💡 " + t("next_best_action_caption", lang))
        st.markdown(f"**{suggestion['label']}**")
        if suggestion.get("page_key") and suggestion["page_key"] in page_key_map:
            target_title = t(page_key_map[suggestion["page_key"]][0], lang)
            if target_title in available_pages and st.button("➡️ " + t("go_btn", lang), key="next_action_btn"):
                st.session_state["pending_nav"] = target_title
                st.rerun()
        elif suggestion.get("action") == "approve_export":
            if st.button("➡️ " + t("go_btn", lang) + " (اعتمد وصدّر)", key="next_action_btn"):
                st.session_state["file_approved"] = True
                st.rerun()

# ============================================
# PAGE 1: DATA PIPELINE (V2)
# ============================================
if page == t("page_pipeline", lang):
    st.header(t("pipeline_header", lang))
    
    if 'raw_data' in st.session_state:
        df = st.session_state['raw_data']
        
        # Backup raw data for comparison
        if st.session_state.get('raw_data_backup') is None:
            st.session_state['raw_data_backup'] = df.copy()
        
        # Pre-Audit
        col1, col2 = st.columns([1, 1])
        with col1:
            st.markdown(f"### {t('initial_audit', lang)}")
            audit = cleaner.audit_data(df)
            c1, c2 = st.columns(2)
            c1.metric(t("rows", lang), audit['shape'][0])
            c2.metric(t("columns", lang), audit['shape'][1])
            
        with col2:
            st.markdown(f"### {t('engine_config', lang)}")
            # Proactive warnings before run
            for w in get_proactive_warnings(df, lang):
                msg = w["message_ar"] if lang == "ar" else w["message_en"]
                (st.warning if w.get("severity") == "warning" else st.info)(msg)
            # Use Session State for values to persist for Smart Refresh
            cleaning_mode = st.radio(t('intel_mode', lang), [t('mode_stat', lang), t('mode_ai', lang) + " (Advanced)"], 
                                     index=1 if st.session_state.get('config_mode') == 'Advanced' else 0,
                                     horizontal=True)
            impute_strat = st.selectbox(t('impute_logic', lang), [t('impute_smart', lang), "Mean", "Median"],
                                         index=0) # Logic for index mapping could be added
            
            # Store keys in session state
            st.session_state['config_mode'] = "Advanced" if t("mode_ai", lang) in cleaning_mode else "Standard"
            st.session_state['config_impute'] = "Smart" if t("impute_smart", lang) in impute_strat else impute_strat.split(" ")[0]
            
            # Advanced Options Toggle
            advanced_opts = st.session_state.get('config_adv_opts', {})
            if t("mode_ai", lang) in cleaning_mode:
                st.markdown("#### ⚙️ Advanced Configuration (AI)")
                c_adv1, c_adv2 = st.columns(2)
                with c_adv1:
                    adv_iterative = st.checkbox("Predictive Imputation (Iterative)", help="Uses other columns to predict missing values.")
                    adv_outlier = st.checkbox("Auto Outlier Removal", help="Remove rows with extreme values instead of capping.")
                with c_adv2:
                    adv_harmonization = st.checkbox("Semantic Harmonization", help="Unify text variations (e.g. USA vs U.S.A).")
                    adv_synthetic = st.checkbox("Synthetic Data Gen", help="Generate instances if data is small (<200 rows).")
                
                advanced_opts = {
                    "iterative_imputation": adv_iterative,
                    "outlier_removal": adv_outlier,
                    "harmonization": adv_harmonization,
                    "synthetic_data": adv_synthetic
                }
                st.session_state['config_adv_opts'] = advanced_opts
            
        st.divider()
        
        if st.button(t("execute_engine", lang), use_container_width=True):
            mode_key = "Advanced" if t("mode_ai", lang) in cleaning_mode else "Standard"
            impute_key = "Smart" if t("impute_smart", lang) in impute_strat else impute_strat.split(" ")[0]
            
            # Reset approval on new run
            st.session_state['file_approved'] = False
            
            # 1. Execute Real Pipeline Logic First (Hidden)
            df_clean, logs, ai_insights, memo = run_pipeline_cached(df, mode_key, impute_key, advanced_options=advanced_opts, lang=lang)
            st.session_state['strategy_memo'] = memo
            
            if df_clean is None:
                st.error(t("integrity_failure", lang))
            else:
                # 2. Cinematic Presentation (Step-by-Step UI)
                import time
                steps_keys = [
                    "step_1_name", "step_2_name", "step_3_name",
                    "step_4_name", "step_5_name", "step_6_name",
                    "step_7_name", "step_8_name", "step_9_name", 
                    "step_10_name", "step_11_name", "step_12_name", "step_13_name"
                ]
                
                # Dedicated UI Containers
                stepper_placeholder = st.empty()
                insight_placeholder = st.empty()
                
                for i, s_key in enumerate(steps_keys):
                    step_display_name = t(s_key, lang)
                    # Update Cyber Stepper
                    with stepper_placeholder:
                        render_cyber_stepper(i + 1, len(steps_keys), step_display_name)
                    
                    # Update Insight Card
                    insight_text = ai_insights.get(step_display_name, t("cleaning_in_progress", lang))
                    with insight_placeholder:
                        render_ai_insight(f"{t('audit_log', lang)}: {step_display_name}", insight_text, type="info")
                    
                    # Simulation delay for better UI UX
                    time.sleep(0.6)
                
                # Update main cleaner instance logs for consistency
                cleaner.cleaning_log_table = logs.to_dict('records')
                st.session_state['cleaned_data'] = df_clean
                st.session_state['cleaning_logs'] = logs
                st.session_state['ai_insights'] = ai_insights
                log_action(current_user.get("id"), current_user.get("email", ""), "pipeline_run", {"rows": len(df_clean), "mode": mode_key})
                track_product_event(
                    current_user.get("id"),
                    current_user.get("email", ""),
                    "pipeline_run",
                    {"rows": int(len(df_clean)), "mode": mode_key},
                    role=current_role,
                    session_id=st.session_state.get("analytics_session_id"),
                )
                # Completion Celebration
                st.balloons()
                st.toast("✅ تم إنجاز المهمة بنجاح! البيانات جاهزة للتحليل.")
                
                # Clear Stepper to make room for results
                stepper_placeholder.empty()
                insight_placeholder.empty()
                
                # Success Message
                st.success("The Data Audit is Complete. Gold Standard applied.")
        
        # Result Display
        if st.session_state.get('cleaned_data') is not None:
            st.success("Data Successfully Processed.")
            _render_next_best_action(next_action, page_key_map, available_pages, lang)
            # Trust Score - Premium Gauge
            quality = governance.compute_quality_score(st.session_state['cleaned_data'], st.session_state['cleaning_logs'])
            
            # Import the new gauge renderer
            from modules.ui import render_trust_gauge
            
            col_gauge, col_info = st.columns([1, 2])
            with col_gauge:
                render_trust_gauge(quality['score'], label="DATA INTEGRITY")
            with col_info:
                st.markdown(f"""
                <div class="glass-card">
                    <h3 style="color: #e2e8f0; margin-bottom: 16px;">🛡️ {quality['badge']}</h3>
                    <p style="color: #94a3b8; font-size: 0.9rem;">
                        Your data has passed <strong>{quality['score']}%</strong> of our integrity checks.
                        This indicates {'excellent' if quality['score'] >= 80 else 'good' if quality['score'] >= 60 else 'moderate'} data quality.
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            # Cleaning Log Table (Decision Log)
            st.markdown("### 📜 سجل القرارات الذكي (Decision Log)")
            if st.session_state['cleaning_logs'] is not None:
                st.dataframe(
                    st.session_state['cleaning_logs'],
                    use_container_width=True,
                    hide_index=True,
                    height=600,  # عرض جميع الـ 10 خطوات بوضوح
                    column_config={
                        "Step": st.column_config.TextColumn("🔖 الخطوة", width="small"),
                        "Action": st.column_config.TextColumn("🎯 الإجراء", width="medium"),
                        "Affected_Data": st.column_config.TextColumn("🔍 البيانات المتأثرة", width="medium"),
                        "Evidence_Columns": st.column_config.TextColumn("📊 الأدلة (Evidence)", width="medium"),
                        "AI Insight": st.column_config.TextColumn("🧠 رؤية المحلل الذكي (AI Insight)", width="large"),
                        "Confidence_Score": st.column_config.TextColumn("🛡️ درجة الثقة", width="small"),
                        "Technical_Reason": st.column_config.TextColumn("🔬 القاعدة التقنية", width="medium"),
                        "Rows Affected": st.column_config.NumberColumn("🔢 الصفوف", format="%d"),
                        "Time": st.column_config.TextColumn("🕒 الوقت", width="small"),
                    }
                )
            
            with st.expander(t("cleaned_preview", lang)):
                st.dataframe(st.session_state['cleaned_data'].head())
            
            # ========== BEFORE/AFTER COMPARISON DASHBOARD ==========
            st.divider()
            if st.session_state.get('raw_data_backup') is not None:
                comparison_metrics = comparison_engine.compute_before_after_metrics(
                    st.session_state['raw_data_backup'],
                    st.session_state['cleaned_data'],
                    st.session_state['cleaning_logs']
                )
                comparison_engine.render_comparison_dashboard(comparison_metrics, lang)
            
            # ========== BUSINESS LOGIC AUDITOR ==========
            st.divider()
            with st.expander(t("logic_auditor_title", lang), expanded=False):
                fixed_df = logic_auditor.render_auditor_ui(st.session_state['cleaned_data'], lang)
                if fixed_df is not None:
                    st.session_state['cleaned_data'] = fixed_df
                    st.success(t("success", lang))
                    st.rerun()
            
            # ========== STRATEGIC AI MEMO ==========
            if st.session_state.get('strategy_memo'):
                st.divider()
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); padding: 25px; border-radius: 15px; border-left: 5px solid #3b82f6; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);">
                {st.session_state['strategy_memo']}
                </div>
                """, unsafe_allow_html=True)

            # ========== RELATIONSHIP ANALYTICS (HEATMAP) ==========
            st.divider()
            st.subheader(f"🔗 {t('relationship_analytics', lang)}")
            
            # Performance Safety: Sample for Heatmap if data is huge (> 100k rows)
            if len(st.session_state['cleaned_data']) > 100000:
                cleaned_df = st.session_state['cleaned_data'].sample(100000, random_state=42).copy()
                st.info(f"💡 {t('performance_sampling_msg', lang)}")
            else:
                cleaned_df = st.session_state['cleaned_data'].copy()
                
            num_df = cleaned_df.select_dtypes(include=[np.number])
            
            if not num_df.empty and len(num_df.columns) > 1:
                corr_matrix = num_df.corr().round(2)
                
                # Visual Heatmap using Plotly
                import plotly.express as px
                fig = px.imshow(
                    corr_matrix, 
                    text_auto=True, 
                    aspect="auto", 
                    color_continuous_scale='RdBu_r',
                    title=t("correlation_heatmap_title", lang)
                )
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="white"))
                st.plotly_chart(fig, use_container_width=True)
                
                # Top Relationships Table
                st.markdown(f"**{t('top_relationships', lang)}**")
                corr_pairs = corr_matrix.unstack().reset_index()
                corr_pairs.columns = ['Var 1', 'Var 2', 'Correlation']
                top_pairs = corr_pairs[corr_pairs['Var 1'] != corr_pairs['Var 2']].sort_values(by='Correlation', ascending=False).head(10)
                st.dataframe(top_pairs, use_container_width=True)
            else:
                st.info(t("no_correlation_data", lang))

            st.divider()
            
            # Excel Export Button - Triple Sheet
            st.markdown(f"### {t('export_title', lang)}")
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); padding: 15px; border-radius: 12px; border: 1px solid #4CAF50; margin: 10px 0;">
                <span style="color: #4CAF50; font-weight: bold;">{t('export_description_title', lang)}</span>
                <ul style="color: #eee; margin-top: 8px;">
                    <li><strong>{t('sheet_1', lang)}:</strong> {t('sheet_cleaned_name', lang)} (Perfectly Formatted Data)</li>
                    <li><strong>{t('sheet_2', lang)}:</strong> {t('sheet_analytics_name', lang)} (Relationship Matrix)</li>
                    <li><strong>{t('sheet_3', lang)}:</strong> {t('sheet_log_name', lang)} (13-Step Audit Log)</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            
            # Prepare Cleaned Data
            cleaned_df = st.session_state['cleaned_data'].copy()
            max_export_rows = int(effective_policy.get("max_export_rows", MAX_ROWS))
            export_allowed = len(cleaned_df) <= max_export_rows
            if not export_allowed:
                st.warning(
                    f"Export limit exceeded for your policy: {len(cleaned_df):,} rows > {max_export_rows:,} rows."
                )
                st.caption("Ask an admin to adjust enterprise entitlements if needed.")
            
            # Prepare localized columns for log
            log_df = st.session_state['cleaning_logs'].copy() if st.session_state['cleaning_logs'] is not None else pd.DataFrame()
            if not log_df.empty:
                localized_columns = {
                    "Step": t("col_step", lang),
                    "Action": t("col_action", lang),
                    "Affected_Data": t("col_affected", lang),
                    "Evidence_Columns": t("col_evidence", lang),
                    "Rows Affected": t("col_rows", lang),
                    "AI Insight": t("col_insight", lang),
                    "Confidence_Score": t("col_confidence", lang),
                    "Technical_Reason": t("col_algo", lang),
                    "Time": t("col_time", lang)
                }
                log_df = log_df.rename(columns=localized_columns)
            
            # Create Excel file in memory with three sheets
            from io import BytesIO
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Sheet 1: Cleaned Data
                sheet_cleaned = t("sheet_cleaned_name", lang)
                cleaned_df.to_excel(writer, sheet_name=sheet_cleaned, index=False)
                
                # Sheet 2: Relationship Analytics
                sheet_analytics = t("sheet_analytics_name", lang)
                if not num_df.empty:
                    corr_matrix = num_df.corr().round(4)
                    corr_matrix.to_excel(writer, sheet_name=sheet_analytics)

                # Sheet 3: Decision Log
                sheet_log = t("sheet_log_name", lang)
                if not log_df.empty:
                    log_df.to_excel(writer, sheet_name=sheet_log, index=False)
                    
                    # Style Headers
                    from openpyxl.styles import Font, PatternFill, Alignment
                    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
                    header_font = Font(color="FFFFFF", bold=True)
                    
                    for s_name in [sheet_cleaned, sheet_analytics, sheet_log]:
                        if s_name in writer.sheets:
                            ws = writer.sheets[s_name]
                            for cell in ws[1]:
                                cell.fill = header_fill
                                cell.font = header_font
                                cell.alignment = Alignment(horizontal="center")

                    # Adjust column widths for Log
                    worksheet = writer.sheets[sheet_log]
                    for column_cells in worksheet.columns:
                        max_length = 0
                        column = column_cells[0].column_letter
                        for cell in column_cells:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except: pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column].width = adjusted_width
                        
                # Also adjust cleaned data sheet
                worksheet_clean = writer.sheets[sheet_cleaned]
                for column_cells in worksheet_clean.columns:
                    max_length = 0
                    column = column_cells[0].column_letter
                    for cell in column_cells:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except: pass
                    adjusted_width = min(max_length + 2, 40)
                    worksheet_clean.column_dimensions[column].width = adjusted_width
            
            output.seek(0)
            
            # Download Button (only after approval)
            if st.session_state.get('file_approved', False) and export_allowed:
                st.download_button(
                    label=t("export_button", lang),
                    data=output,
                    file_name=f"{t('sheet_cleaned_name', lang).replace(' ', '_')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            else:
                if st.button(t("approve_file", lang), use_container_width=True) and export_allowed:
                    st.session_state['file_approved'] = True
                    st.rerun()

    else:
        st.info("Please upload a dataset or enable Demo Mode to start.")

# ============================================
# PAGE 2: SEMANTIC LOGIC
# ============================================
# ============================================
# PAGE 2: UNIVERSAL DASHBOARDView
# ============================================
elif page == t("page_semantic", lang):
    st.header(t("semantic_header", lang))
    if st.session_state.get('cleaned_data') is not None:
        _render_next_best_action(next_action, page_key_map, available_pages, lang)

    if st.session_state.get('cleaned_data') is not None:
        df = st.session_state['cleaned_data']
        
        # Dashboard Controls Toggle
        c1, c2 = st.columns([8, 2])
        edit_mode = c2.checkbox("🛠️ Edit Mode", value=False, help="Enable interactive chart controls to adjust visualizations.")
        
        # 1. Universal Dashboard View (Primary)
        analysis = run_semantic_analysis_cached(df, st.session_state.get('file_fingerprint'))

        if current_role in ['student', 'tech_engineer']:
            t1, t2, t3 = st.tabs(["📊 Universal Dashboard", "🐍 Python Code Lab", "🔬 Advanced Graph Lab"])
            with t1:
                dash_engine.render_universal_dashboard(df, metrics=analysis.get("detected_metrics", []), lang=lang, show_controls=edit_mode)
            
            with t2:
                st.markdown("### 🐍 Python Analytics Sandbox")
                st.info("Write Python code to analyze the `df` variable. Use `st.pyplot()` or `st.plotly_chart()` to render.")
                code = st.text_area("Python Script", value="import matplotlib.pyplot as plt\nimport seaborn as sns\n\n# Example: Correlation Heatmap\nfig, ax = plt.subplots()\nsns.heatmap(df.corr(numeric_only=True), annot=True, ax=ax)\nst.pyplot(fig)", height=250)
                if st.button("▶️ Run Script", use_container_width=True):
                    try:
                        # Local namespace with the dataframe
                        local_vars = {
                            "df": df, 
                            "st": st, 
                            "plt": plt, 
                            "sns": sns, 
                            "np": np, 
                            "pd": pd,
                            "px": px,
                            "go": go,
                            "stats": stats
                        }
                        exec(code, {}, local_vars)
                    except Exception as e:
                        st.error(f"Execution Error: {e}")

            with t3:
                st.markdown("### 🔬 Advanced Research Graphs")
                c1, c2 = st.columns(2)
                g_type = c1.selectbox("Select Graph Type", ["Correlation Heatmap", "Distplot Matrix", "Boxplot Outliers", "Violin Distribution"])
                target_col = c2.selectbox("Select Target Column", df.select_dtypes(include=[np.number]).columns.tolist())
                
                if st.button("🎨 Generate Research Graph", use_container_width=True):
                    if g_type == "Correlation Heatmap":
                        import plotly.express as px
                        fig = px.imshow(df.corr(numeric_only=True), text_auto=True, title="Feature Correlation")
                        st.plotly_chart(fig, use_container_width=True)
                    elif g_type == "Distplot Matrix":
                        import plotly.figure_factory as ff
                        numeric_data = df.select_dtypes(include=[np.number]).dropna()
                        if not numeric_data.empty:
                            fig = ff.create_distplot([numeric_data[c] for c in numeric_data.columns[:min(3, len(numeric_data.columns))]], numeric_data.columns[:3].tolist())
                            st.plotly_chart(fig, use_container_width=True)
                    elif g_type == "Boxplot Outliers":
                        import plotly.express as px
                        fig = px.box(df, y=target_col, points="all", title=f"Outlier Analysis: {target_col}")
                        st.plotly_chart(fig, use_container_width=True)
                    elif g_type == "Violin Distribution":
                        import plotly.express as px
                        fig = px.violin(df, y=target_col, box=True, points="all", title=f"Density/Distribution: {target_col}")
                        st.plotly_chart(fig, use_container_width=True)

        else:
            dash_engine.render_universal_dashboard(df, metrics=analysis.get("detected_metrics", []), lang=lang, show_controls=edit_mode)
        
        st.divider()

        # --- 2. Custom Metric Playground ---
        st.markdown(f"### {t('custom_metric_title', lang)}")
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 2, 2])
            
            num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            
            m_col = c1.selectbox(t("select_col_to_fix", lang), num_cols, key="custom_m_col")
            m_agg = c2.selectbox(t("agg_type_label", lang), ["Sum", "Average", "Count", "Distinct Count", "Min", "Max"], key="custom_m_agg")
            
            if st.button("✨ " + t("btn_save", lang), key="render_custom_kpi", use_container_width=True):
                # Calculate value
                if m_agg == "Sum": val = df[m_col].sum()
                elif m_agg == "Average": val = df[m_col].mean()
                elif m_agg == "Count": val = len(df)
                elif m_agg == "Distinct Count": val = df[m_col].nunique()
                elif m_agg == "Min": val = df[m_col].min()
                elif m_agg == "Max": val = df[m_col].max()
                
                # Format using semantic logic for consistency
                formatted = semantic.format_value(val, is_currency=any(x in m_col.lower() for x in ['revenue', 'sales', 'cost', 'profit', 'price']))
                
                st.session_state['custom_kpi_result'] = {
                    "label": f"{m_agg} of {m_col}",
                    "value": formatted,
                    "algo": f"{m_agg}({m_col})"
                }
            
            if 'custom_kpi_result' in st.session_state:
                res = st.session_state['custom_kpi_result']
                st.divider()
                st.metric(label=res['label'], value=res['value'])
                st.caption(f"⚙️ {res['algo']}")

            # Auto Relationship Discovery
            rels = discover_relationships(df, top_n=8)
            if rels:
                with st.expander("🔗 " + t("top_relationships_title", lang), expanded=False):
                    rel_df = pd.DataFrame(rels)
                    st.dataframe(rel_df, use_container_width=True, hide_index=True)
                    st.caption(t("relationship_discovery_caption", lang))
        
        # 2. Tech Engine Details (Collapsed)
        with st.expander(t("semantic_header", lang) + " (Technical Details)", expanded=False):
            # Original Semantic Logic
            analysis = run_semantic_analysis_cached(df, st.session_state.get('file_fingerprint'))
            st.json(analysis.get("metadata", {}))
            
            # Detected Concepts UI
            st.markdown(f"### {t('detected_metrics_title', lang)}")
            cols = st.columns(3)
            metrics = [m['name'] for m in analysis.get("detected_metrics", [])]
            for i, m in enumerate(metrics):
                cols[i%3].success(f"📊 {m}")
            # Column confidence (0-100)
            st.markdown("### " + t("column_confidence_title", lang))
            conf_list = [(c, intelligence.calculate_confidence(c, semantic.knowledge_base)) for c in df.columns]
            conf_list.sort(key=lambda x: -x[1])
            for col_name, score in conf_list[:15]:
                st.caption(f"{col_name}: **{score}%**")
             
    else:
        warning_msg = t("import_data_warning", lang) if current_role in ['manager', 'employee'] else t("no_data_warning", lang)
        st.warning(warning_msg)

# ============================================
# PAGE 3: PRO DASHBOARD
# ============================================
elif page == t("page_dashboard", lang):
    st.header(t("dashboard_header", lang))
    
    if st.session_state['cleaned_data'] is not None:
        base_df = st.session_state['cleaned_data']
        perf_summary = summarize_dataset(base_df)

        use_optimized = False
        if perf_summary["tier"] == "large":
            use_optimized = st.toggle(
                "Performance Mode (use optimized extract)",
                value=True,
                key="dashboard_perf_mode",
                help="Uses pre-aggregated data to speed up charts on large datasets.",
            )
            if use_optimized:
                if st.session_state.get("perf_extract_status") == "ready":
                    df = _get_dashboard_render_df(base_df)
                    meta = st.session_state.get("perf_extract_meta", {})
                    st.caption(
                        f"⚡ Optimized view active: {meta.get('strategy', 'extract')} "
                        f"({meta.get('extract_rows', len(df)):,} rows)"
                    )
                else:
                    st.info("Preparing optimized extract... using full dataset until ready.")
                    _start_perf_extract_async(base_df, st.session_state.get("file_fingerprint"), force=False)
                    df = base_df
            else:
                df = base_df
        else:
            df = base_df
        
        # 1. Persona Locking (Strict RBAC)
        # We map the internal role (lowercase) to the Dashboard Persona Key (Title Case)
        # 'manager' -> 'Manager', 'employee' -> 'Employee', 'analyst' -> 'Analyst'
        persona = current_role.title()
        
        # Exceptions: Admin or Student might default to Analyst or Manager view for now
        if persona not in ['Manager', 'Analyst', 'Employee']:
             persona = 'Analyst' # Default fallback
        
        st.caption(f"🔒 {t('d_view_locked', lang)}: **{persona}**")
        domain_info = st.session_state.get("data_domain") or (st.session_state.get("ai_blueprint") or {}).get("domain")
        if domain_info:
            d, sub, conf = domain_info.get("domain", ""), domain_info.get("subdomain", ""), domain_info.get("confidence", 0)
            st.caption(f"🏷️ {t('detected_domain', lang)}: **{d}**" + (f" — {sub}" if sub else "") + f" ({conf}%)")
        active_pack = st.session_state.get("selected_domain_pack", "generic")
        st.caption(f"📦 Domain Pack: **{get_pack_title(active_pack)}**")
        pack_kpis = compute_pack_kpis(df, active_pack)
        if pack_kpis:
            metric_cols = st.columns(min(4, len(pack_kpis)))
            for idx, kpi in enumerate(pack_kpis[:4]):
                metric_cols[idx].metric(kpi["label"], kpi["value"])
        for alert in generate_pack_alerts(df, active_pack):
            if alert.get("severity") == "critical":
                st.error(f"{alert.get('title')}: {alert.get('message')}")
            elif alert.get("severity") == "warning":
                st.warning(f"{alert.get('title')}: {alert.get('message')}")
            elif alert.get("severity") == "success":
                st.success(f"{alert.get('title')}: {alert.get('message')}")
            else:
                st.info(f"{alert.get('title')}: {alert.get('message')}")
        with st.expander("Active Pack Rules", expanded=False):
            for rule in get_pack_rules(active_pack):
                st.caption(f"• {rule}")
        _render_next_best_action(next_action, page_key_map, available_pages, lang)
        # 2. Insight Engine (V2 - Top Cards)
        st.subheader(t("persona_insights_title", lang, persona=persona))
        mode = "Standard" # Default
        
        # Generate Insights on the fly
        insights = intelligence.generate_insights(df, mode=mode)
        
        # FIlter insights by Persona relevance (Heuristic)
        display_insights = []
        if persona == "Manager":
            # Manager sees Risks and Opportunities (High Impact)
            display_insights = [i for i in insights if i['impact'] == 'High']
        elif persona == "Analyst":
            # Analyst sees Anomalies and Trends
            display_insights = insights 
        else:
            # Employee sees Operational Trends
            display_insights = [i for i in insights if i['type'] == '[Trend]']
            
        if display_insights:
            cols = st.columns(min(len(display_insights), 3))
            for idx, ins in enumerate(display_insights[:3]):
                with cols[idx]:
                    emoji = "⚠️" if ins['type'] == '[Risk]' else "🚀" if ins['type'] == '[Opportunity]' else "ℹ️"
                    st.markdown(f"**{emoji} {ins['title']}**")
                    st.caption(ins['description'])
                    with st.popover("Explain"):
                        st.write(intelligence.get_decision_metadata(ins['title']))
        else:
            st.info("No critical insights found for this persona.")
            
        st.divider()
        
        # 3. Render Dashboard
        # Check if we have an AI blueprint, otherwise use Fallback
        
        # Auto-generate blueprint if missing (Zero-AI Rule Based)
        if st.session_state['ai_blueprint'] is None:
             # architect initialized globally
             blueprint = architect.generate_strategy(df)
             domain_info = detect_domain(df, ai_config)
             blueprint["domain"] = domain_info
             st.session_state["data_domain"] = domain_info
             if st.session_state.get("selected_domain_pack", "generic") == "generic":
                 st.session_state["selected_domain_pack"] = resolve_pack_from_domain(domain_info)
             st.session_state['ai_blueprint'] = blueprint

        dashboard_blueprint = apply_domain_pack(
            st.session_state.get("ai_blueprint"),
            st.session_state.get("selected_domain_pack", "generic"),
            df,
        )
        
        # Determine Persona Mode
        # Only show Manual Explorer if requested (e.g. via toggle or separate page, 
        # but user asked for "option inside the page").
        
        # Determine Persona Mode
        # Only show Manual Explorer if requested
        
        # RESTRICT MODES BASED ON PERMISSIONS
        if current_role == 'analyst':
            # Analyst sees EVERYTHING: Persona, Custom, AI
            dash_mode_labels = [t("mode_persona", lang), t("mode_custom", lang), t("mode_ai", lang)]
            dash_mode_selected = st.radio(t("dashboard_mode", lang), dash_mode_labels, horizontal=True, label_visibility="collapsed")
        else:
            # Manager/Employee are locked focused on their Persona View (No Custom Explorer)
            dash_mode_selected = t("mode_persona", lang)
        
        if dash_mode_selected == t("mode_persona", lang):
            dash_engine.render_persona_dashboard(df, dashboard_blueprint, persona)
        elif dash_mode_selected == t("mode_ai", lang):
            dash_engine.render_interactive_dashboard(df, dashboard_blueprint, persona)
        else:
            dash_engine.render_manual_explorer(df, persona)

    else:
        warning_msg = t("import_data_warning", lang) if current_role in ['manager', 'employee'] else t("clean_first", lang)
        st.warning(warning_msg)

# ============================================
# PAGE 4: REMOVED (Consolidated into Floating AI Nexus)
# ============================================

# ============================================
# PAGE 4: FORECASTING
# ============================================
elif page == t("page_forecasting", lang):
    render_forecasting_page(current_role=current_role, lang=lang)

# ============================================
# PAGE 5: SETTINGS
# ============================================
elif page == t("page_settings", lang):
    render_settings_page(current_user=current_user, ai_config=ai_config, lang=lang)

# PAGE 6: ADMIN CONTROL ROOM
# ============================================
elif page == t("page_admin", lang):
    from modules.ui import admin_password_gate
    
    st.markdown(f"<h2>🛠️ {t('admin_header', lang)}</h2>", unsafe_allow_html=True)
    
    # Tech Engineer Bypass: They don't need a password because they are THE engineer.
    is_engineer = current_role == 'tech_engineer'
    
    if is_engineer or admin_password_gate():
        # 1. High-Level KB Stats
        confirmed = semantic.knowledge_base.get("confirmed_rules", {})
        metric_count = len(confirmed.get("metrics", {}))
        concept_count = len(confirmed.get("concepts", {}))
        total_learned = metric_count + concept_count
        
        st.markdown(f"""
        <div class="stCard" style="margin-bottom: 25px; border-left: 5px solid #7c3aed;">
            <div style="display: flex; align-items: center; gap: 15px;">
                <div style="font-size: 2.5rem;">🧠</div>
                <div>
                    <h3 style="margin:0;">Knowledge System Status</h3>
                    <p style="margin:0; color: var(--text-secondary);">Currently holding <strong>{total_learned}</strong> verified business rules.</p>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        tab_suggest, tab_rules, tab_lab, tab_health, tab_iam, tab_product, tab_system = st.tabs([
            "💡 " + t("tab_conflicts", lang), 
            "📚 " + t("tab_golden_rules", lang), 
            "🧪 Training Lab",
            "📡 Platform Health",
            "🏢 Enterprise IAM",
            "📈 Product Analytics",
            "⚙️ " + t("tab_fingerprints", lang)
        ])
        
        with tab_suggest:
            st.markdown("<h3>Review Pending AI Suggestions</h3>", unsafe_allow_html=True)
            suggestions, conflicts = architect.get_all_suggestions()
            
            if conflicts:
                st.markdown(f"<h4>⚠️ {t('active_conflicts_title', lang)}</h4>", unsafe_allow_html=True)
                for col, data in conflicts.items():
                    is_ai_proposal = data.get('status') == "AI_Proposed_Change"
                    border_color = "#3b82f6" if is_ai_proposal else "#ef4444"
                    status_text = "🤖 AI suggests updating this Golden Rule" if is_ai_proposal else "⚔️ User Conflict with existing rule"
                    
                    st.markdown(f"""
                    <div class="kpi-card" style="border-left-color: {border_color}; margin-bottom:15px;">
                        <div style="font-size:0.75rem; color:{border_color}; font-weight:800; margin-bottom:5px;">{status_text}</div>
                        <strong style="color:var(--text-primary);">Column: {col}</strong><br>
                        <div style="display:flex; gap:20px; margin-top:10px;">
                            <div><small>Master Rule:</small><br><strong>{data.get('confirmed_val') or data.get('suggestion_val')}</strong></div>
                            <div><small>Proposal:</small><br><strong style="color:#7c3aed;">{data['user_val']}</strong></div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    c1, c2 = st.columns(2)
                    if c1.button(t("btn_keep_original", lang), key=f"keep_{col}", use_container_width=True):
                        semantic.knowledge_base["conflicts"].pop(col)
                        semantic._save_knowledge()
                        st.rerun()
                    if c2.button(t("btn_accept_new", lang), key=f"accept_{col}", use_container_width=True):
                        architect.resolve_conflict(col, data['user_val'])
                        st.rerun()
                st.divider()

            # --- AI SUGGESTIONS ---
            if suggestions:
                st.markdown("<h4>✨ AI & User Discoveries</h4>", unsafe_allow_html=True)
                for col, data in list(suggestions.items()):
                    val = data.get('type') if isinstance(data, dict) else data
                    usage = data.get('usage_count', 1) if isinstance(data, dict) else 1
                    
                    st.markdown(f"""
                    <div class="product-item" style="background: rgba(124, 58, 237, 0.05); padding: 15px; margin-bottom:10px;">
                        <div style="flex:1;">
                            <div style="font-weight:800; color:var(--text-primary);">{col}</div>
                            <div style="font-size:0.85rem; color:var(--text-secondary);">Suggested Type: <span style="color:#7c3aed; font-weight:700;">{val}</span> (Used {usage} times)</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    c1, c2, _ = st.columns([1, 1, 2])
                    if c1.button("✅ " + t("btn_approve", lang), key=f"appr_sug_{col}", use_container_width=True):
                        architect.resolve_conflict(col, val)
                        if col in semantic.knowledge_base["user_suggestions"]:
                            semantic.knowledge_base["user_suggestions"].pop(col)
                        semantic._save_knowledge()
                        st.rerun()
                    if c2.button("❌ " + t("btn_reject", lang), key=f"rej_sug_{col}", use_container_width=True):
                        if col in semantic.knowledge_base["user_suggestions"]:
                            semantic.knowledge_base["user_suggestions"].pop(col)
                        semantic._save_knowledge()
                        st.rerun()
            elif not conflicts:
                st.info("💡 " + t("no_pending_suggestions", lang))
                st.caption(t("check_golden_rules_msg", lang))

        with tab_rules:
            st.markdown(f"<h3>{t('manage_rules_title', lang)}</h3>", unsafe_allow_html=True)
            
            for target in ["metrics", "concepts"]:
                st.markdown(f"<h4>{target.title()}</h4>", unsafe_allow_html=True)
                rules = confirmed.get(target, {})
                if not rules:
                    st.info(t("no_rules_yet", lang, target=target))
                else:
                    for col, val in list(rules.items()):
                        c1, c2 = st.columns([4, 1])
                        with c1:
                            st.markdown(f"""
                            <div class="product-item">
                                <div style="flex:1;">
                                    <strong style="color:var(--text-primary);">{col}</strong> &rarr; <code style="color:#7c3aed; background:rgba(124,58,237,0.1); padding:2px 6px; border-radius:4px;">{val}</code>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                        with c2:
                            with st.popover("✏️"):
                                new_val = st.selectbox("New Type", ["Metric", "Identifier", "Category", "Currency", "Time Dimension"], key=f"edit_val_{target}_{col}")
                                if st.button("Update", key=f"upd_{target}_{col}", use_container_width=True):
                                    is_metric = new_val in ["Metric", "Currency"]
                                    architect.update_golden_rule(col, new_val, is_metric=is_metric)
                                    st.success("Updated!")
                                    st.rerun()
                                if st.button(t("btn_delete", lang), key=f"del_{target}_{col}", type="primary", use_container_width=True):
                                    architect.delete_golden_rule(col, is_metric=(target=="metrics"))
                                    st.rerun()
            
        with tab_lab:
            st.markdown(f"### {t('live_correction_title', lang)}", unsafe_allow_html=True)
            if st.session_state.get('cleaned_data') is not None:
                c_df = st.session_state['cleaned_data']
                with st.form("admin_live_training"):
                    col_sel = st.selectbox(t("select_col_to_fix", lang), c_df.columns)
                    new_type = st.selectbox(t("correct_type", lang), ["Metric", "Identifier", "Category", "Currency", "Time Dimension"])
                    agg_type = st.selectbox(t("agg_type_label", lang), ["Sum", "Average", "Count", "Distinct Count", "Std Dev"])
                    
                    if st.form_submit_button("✅ " + t("btn_save", lang), use_container_width=True):
                        is_metric = new_type in ["Metric", "Currency"]
                        semantic.learn_from_feedback(
                            col_sel, 
                            new_type, 
                            persona="Admin", 
                            is_metric=is_metric,
                            aggregation=agg_type if is_metric else None
                        )
                        st.success("✅ " + t("ai_learned_msg", lang))
                        st.cache_data.clear()
                        st.rerun()
            else:
                st.warning(t("no_data_warning", lang))

            st.divider()
            st.markdown("### 🧪 معمل التدريب اليدوي (Manual Training Lab)", unsafe_allow_html=True)
            st.caption("هنا يمكنك رفع ملفات لتدريب المنصة فقط دون تحليلها داشبورد.")
            
            # --- 1. Manual Upload for Training ---
            train_file = st.file_uploader("Upload Data for Global Training", type=['csv', 'xlsx'], key="admin_train_file")
            if train_file:
                if st.button("🚀 Start Learning Process", type="primary"):
                    try:
                        # Load data
                        t_df = pd.read_csv(train_file) if train_file.name.endswith('csv') else pd.read_excel(train_file)
                        # Trigger trainer
                        tid = bg_trainer.start_training(t_df, ai_config, name=f"Manual: {train_file.name}", is_manual=True)
                        st.success(f"Training Task Queued: {tid}")
                    except Exception as ex:
                        st.error(f"Failed to load file: {ex}")
            
            st.divider()
            
            # --- 2. Active Tasks Monitor ---
            st.markdown("#### 📡 شاشة المراقبة (Activity Monitor)")
            all_tasks = bg_trainer.get_all_tasks()
            if not all_tasks:
                st.info("No active training tasks.")
            else:
                for tinfo in all_tasks:
                    color = "#10b981" if tinfo['status'] == "Completed" else "#3b82f6"
                    with st.container(border=True):
                        c1, c2 = st.columns([3, 1])
                        c1.markdown(f"**{tinfo['name']}**")
                        c1.caption(f"Status: {tinfo['status']}")
                        c2.metric("New Rules", tinfo['new_discoveries'])
                        st.progress(tinfo['progress'] / 100)
            
            st.divider()
            
            # --- 3. Moderation Inbox ---
            st.markdown(f"#### 📥 صندوق المراجعة (Moderation Inbox)")
            mod_data = moderator.get_pending_moderation()
            if mod_data['count'] > 0:
                st.warning(f"You have {mod_data['count']} pending items to review.")
                if st.button("Confirm All Patterns (Batch Approval)", use_container_width=True):
                    with st.spinner("Approving patterns..."):
                        moderator.approve_all()
                        st.success("All patterns approved!")
                        st.rerun()
            else:
                st.success("Everything is up to date. No pending patterns.")

        with tab_health:
            st.markdown("### Unified Health & Monitoring")
            snapshot = _collect_platform_health_snapshot()

            system_summary = snapshot.get("system_summary", {}) or {}
            queue_status = snapshot.get("queue_status", {}) or {}
            cache_stats = snapshot.get("cache", {}) or {}
            refresh_state = snapshot.get("refresh", {}) or {}

            c_h1, c_h2, c_h3, c_h4 = st.columns(4)
            c_h1.metric("System", str(system_summary.get("status", "unknown")).upper())
            c_h2.metric("CPU %", f"{system_summary.get('cpu', {}).get('current', 0):.1f}")
            c_h3.metric("Memory %", f"{system_summary.get('memory', {}).get('current', 0):.1f}")
            c_h4.metric("Disk %", f"{system_summary.get('disk', {}).get('current', 0):.1f}")

            c_h5, c_h6, c_h7, c_h8 = st.columns(4)
            c_h5.metric("Queue Pending", int(queue_status.get("pending_count", 0)))
            c_h6.metric("Queue Running", int(queue_status.get("running_count", 0)))
            c_h7.metric("Cache Keys", int(cache_stats.get("total_keys", 0)) if isinstance(cache_stats, dict) else 0)
            c_h8.metric("Refresh Alerts", int(refresh_state.get("alerts_count", 0)))
            api_state = snapshot.get("api", {})
            st.caption(
                f"API: {api_state.get('status', 'unknown')} "
                f"(enabled={api_state.get('enabled', False)}, port={api_state.get('port', 'n/a')})"
            )

            st.divider()
            st.markdown("#### Component Health Checks")
            checks = snapshot.get("health_checks", {}).get("checks", {})
            if checks:
                checks_df = pd.DataFrame(
                    [
                        {
                            "component": name,
                            "status": info.get("status", "unknown"),
                            "healthy": info.get("healthy", False),
                            "error": info.get("error", ""),
                        }
                        for name, info in checks.items()
                    ]
                )
                st.dataframe(checks_df, use_container_width=True, hide_index=True)
            else:
                st.info("No health check data available yet.")

            st.divider()
            st.markdown("#### Queue & Throughput")
            q_stats = snapshot.get("queue_stats", {})
            col_q1, col_q2, col_q3 = st.columns(3)
            col_q1.metric("Success Rate", f"{float(q_stats.get('success_rate', 0))*100:.1f}%")
            col_q2.metric("Avg Job Duration (s)", f"{float(q_stats.get('avg_duration', 0)):.2f}")
            col_q3.metric("Failed Jobs (24h)", int(q_stats.get("failed", 0)))

            c_action1, c_action2 = st.columns(2)
            if c_action1.button("Queue Test Job", key="queue_test_job_btn", use_container_width=True):
                job = job_queue.submit_job(
                    name="health_probe",
                    job_type="extract",
                    priority=5,
                    metadata={"trigger": "health_tab"},
                )
                st.success(f"Queued job: {job.id}")
            if c_action2.button("Refresh Health Snapshot", key="refresh_health_snapshot_btn", use_container_width=True):
                st.rerun()

            timeline_df = operations_dashboard.create_job_timeline(hours=24)
            if not timeline_df.empty:
                st.dataframe(
                    timeline_df.sort_values(by="start_time", ascending=False).head(20),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.caption("No recent job timeline yet.")

            st.divider()
            st.markdown("#### Data Refresh & Performance")
            perf_state = snapshot.get("performance", {})
            st.caption(
                f"Refresh enabled: {refresh_state.get('enabled', False)} | "
                f"Last run: {refresh_state.get('last_run')} | "
                f"Next run: {refresh_state.get('next_run')}"
            )
            st.caption(f"Performance extract status: {perf_state.get('status', 'idle')}")
            if st.session_state.get("refresh_alerts"):
                for item in st.session_state["refresh_alerts"][:10]:
                    st.caption(f"[{item.get('severity', 'warning').upper()}] {item.get('time')} - {item.get('title')}")

            st.divider()
            st.markdown("#### Go-Live Readiness")
            launch_product_snapshot = get_product_analytics_snapshot(days=30)
            launch_audit_rows = read_audit_entries(limit=2000)
            launch_iam_status = {
                "sso_configured": bool(os.environ.get("DDE_SSO_JWT_SECRET", "").strip()),
                "sso_enforced": is_sso_enforced(),
                "scim_ready": True,
            }
            launch_security = get_login_security_summary(limit=500)
            go_live_report = calculate_go_live_readiness(
                snapshot,
                launch_iam_status,
                launch_product_snapshot,
                len(launch_audit_rows),
                launch_security,
            )

            c_g1, c_g2, c_g3 = st.columns(3)
            c_g1.metric("Launch Score", f"{go_live_report.get('score_pct', 0):.1f}%")
            c_g2.metric("Critical Checks", f"{go_live_report.get('critical_passed', 0)}/{go_live_report.get('critical_total', 0)}")
            c_g3.metric("Go/No-Go", "GO" if go_live_report.get("go_live_ready") else "NO-GO")
            if go_live_report.get("go_live_ready"):
                st.success("Platform meets the minimum go-live gate.")
            else:
                st.warning("Go-live gate not met yet. Resolve open critical checks first.")

            report_items = go_live_report.get("items", [])
            if report_items:
                launch_df = pd.DataFrame(report_items)
                cols = [c for c in ["area", "check", "status", "critical", "score", "weight", "value", "target"] if c in launch_df.columns]
                st.dataframe(launch_df[cols], use_container_width=True, hide_index=True)

            next_actions = go_live_report.get("next_actions", [])
            if next_actions:
                st.markdown("**Recommended actions**")
                for action in next_actions:
                    st.caption(f"- {action}")

            go_live_download_clicked = st.download_button(
                "Download Go-Live Report (JSON)",
                data=export_go_live_report_json(go_live_report),
                file_name=f"go_live_readiness_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True,
                key="go_live_report_download_btn",
            )
            if go_live_download_clicked:
                track_product_event(
                    current_user.get("id"),
                    current_user.get("email", ""),
                    "go_live_report_download",
                    {"score_pct": go_live_report.get("score_pct", 0)},
                    role=current_role,
                    session_id=st.session_state.get("analytics_session_id"),
                )

            with st.expander("Raw Health Snapshot", expanded=False):
                st.json(snapshot)

        with tab_iam:
            st.markdown("### Enterprise IAM Readiness")
            sso_secret_set = bool(os.environ.get("DDE_SSO_JWT_SECRET", "").strip())
            sso_enforced_flag = is_sso_enforced()
            c_i1, c_i2, c_i3 = st.columns(3)
            c_i1.metric("SSO Configured", "YES" if sso_secret_set else "NO")
            c_i2.metric("SSO Enforced", "YES" if sso_enforced_flag else "NO")
            c_i3.metric("SCIM Ready", "YES")
            st.caption(
                "Supports enterprise SSO token login (OIDC/JWT style), SCIM-style provisioning, "
                "per-user entitlements, and audit export."
            )

            st.divider()
            st.markdown("#### Login Security Guard")
            security_summary = get_login_security_summary(limit=500)
            c_s1, c_s2, c_s3, c_s4 = st.columns(4)
            c_s1.metric("Blocked Accounts", int(security_summary.get("blocked_accounts", 0)))
            c_s2.metric("Tracked Accounts", int(security_summary.get("tracked_accounts", 0)))
            c_s3.metric("Failed Attempts", int(security_summary.get("total_failed_attempts", 0)))
            c_s4.metric(
                "Policy",
                f"{int(security_summary.get('max_attempts', 5))} tries / {int(security_summary.get('lock_minutes', 15))} min lock",
            )

            login_security_rows = security_summary.get("accounts", [])
            if login_security_rows:
                sec_df = pd.DataFrame(login_security_rows).copy()
                if "remaining_seconds" in sec_df.columns:
                    sec_df["remaining_minutes"] = sec_df["remaining_seconds"].apply(lambda s: int((int(s) + 59) / 60) if int(s) > 0 else 0)
                view_cols = [c for c in ["email", "failed_attempts", "blocked", "remaining_minutes", "locked_until", "last_failed_at", "last_success_at"] if c in sec_df.columns]
                st.dataframe(sec_df[view_cols], use_container_width=True, hide_index=True)

                blocked_emails = [row.get("email", "") for row in login_security_rows if row.get("blocked")]
                blocked_emails = [e for e in blocked_emails if e]
                if blocked_emails:
                    col_unlock1, col_unlock2 = st.columns([3, 1])
                    unlock_email = col_unlock1.selectbox("Unlock account", blocked_emails, key="unlock_login_select")
                    if col_unlock2.button("Unlock", key="unlock_login_btn", use_container_width=True):
                        if clear_login_lock(unlock_email):
                            log_action(current_user.get("id"), current_user.get("email", ""), "login_unlock", {"user_email": unlock_email})
                            track_product_event(
                                current_user.get("id"),
                                current_user.get("email", ""),
                                "login_unlock",
                                {"user_email": unlock_email},
                                role=current_role,
                                session_id=st.session_state.get("analytics_session_id"),
                            )
                            st.success(f"Unlocked: {unlock_email}")
                        else:
                            st.error("Unable to unlock the selected account.")
            else:
                st.caption("No failed-login records yet.")

            st.divider()
            st.markdown("#### SCIM Provisioning")
            scim_file = st.file_uploader(
                "Upload SCIM JSON payload",
                type=["json"],
                key="scim_payload_file",
            )
            if scim_file and st.button("Apply SCIM Provisioning", key="apply_scim_btn", use_container_width=True):
                try:
                    payload = json.loads(scim_file.getvalue().decode("utf-8"))
                    result = provision_scim_users(payload)
                    log_action(current_user.get("id"), current_user.get("email", ""), "scim_provision", result)
                    track_product_event(
                        current_user.get("id"),
                        current_user.get("email", ""),
                        "scim_provision",
                        result,
                        role=current_role,
                        session_id=st.session_state.get("analytics_session_id"),
                    )
                    st.success(
                        f"Processed={result.get('processed', 0)} | "
                        f"Updated={result.get('created_or_updated', 0)} | "
                        f"Deactivated={result.get('deactivated', 0)} | "
                        f"Errors={result.get('errors', 0)}"
                    )
                    if result.get("messages"):
                        st.warning(result["messages"][:5])
                except Exception as e:
                    st.error(f"Failed to apply SCIM payload: {e}")

            st.divider()
            st.markdown("#### Fine-Grained Entitlements")
            users_list = list_users(limit=500)
            if users_list:
                user_map = {u["email"]: u for u in users_list}
                selected_email = st.selectbox(
                    "Select user",
                    list(user_map.keys()),
                    key="entitlement_user_select",
                )
                selected_user = user_map[selected_email]
                current_ent = get_user_entitlements(selected_email)
                catalog = get_permission_catalog()

                grant_pages = st.multiselect(
                    "Grant pages",
                    options=catalog.get("pages", []),
                    default=current_ent.get("grant_pages", []),
                    key="ent_grant_pages",
                )
                deny_pages = st.multiselect(
                    "Deny pages",
                    options=catalog.get("pages", []),
                    default=current_ent.get("deny_pages", []),
                    key="ent_deny_pages",
                )
                grant_features = st.multiselect(
                    "Grant features",
                    options=catalog.get("features", []),
                    default=current_ent.get("grant_features", []),
                    key="ent_grant_features",
                )
                deny_features = st.multiselect(
                    "Deny features",
                    options=catalog.get("features", []),
                    default=current_ent.get("deny_features", []),
                    key="ent_deny_features",
                )
                data_scope = st.selectbox(
                    "Data scope",
                    options=["organization", "department", "team", "sandbox", "restricted"],
                    index=["organization", "department", "team", "sandbox", "restricted"].index(
                        current_ent.get("data_scope", "department")
                    )
                    if current_ent.get("data_scope", "department") in ["organization", "department", "team", "sandbox", "restricted"]
                    else 1,
                    key="ent_data_scope",
                )
                max_export_rows = st.number_input(
                    "Max export rows",
                    min_value=1000,
                    max_value=10_000_000,
                    value=int(current_ent.get("max_export_rows", 500_000)),
                    step=10_000,
                    key="ent_max_export_rows",
                )
                can_view_financial = st.checkbox(
                    "Can view financial fields",
                    value=bool(current_ent.get("can_view_financial", selected_user.get("role") != "employee")),
                    key="ent_can_view_financial",
                )

                c_ent1, c_ent2 = st.columns(2)
                if c_ent1.button("Save Entitlements", key="save_entitlements_btn", use_container_width=True):
                    payload = {
                        "grant_pages": grant_pages,
                        "deny_pages": deny_pages,
                        "grant_features": grant_features,
                        "deny_features": deny_features,
                        "data_scope": data_scope,
                        "max_export_rows": int(max_export_rows),
                        "can_view_financial": bool(can_view_financial),
                        "updated_at": datetime.utcnow().isoformat() + "Z",
                        "updated_by": current_user.get("email", ""),
                    }
                    set_user_entitlements(selected_email, payload)
                    log_action(current_user.get("id"), current_user.get("email", ""), "entitlements_update", {"user_email": selected_email})
                    track_product_event(
                        current_user.get("id"),
                        current_user.get("email", ""),
                        "entitlements_update",
                        {"user_email": selected_email},
                        role=current_role,
                        session_id=st.session_state.get("analytics_session_id"),
                    )
                    st.success("Entitlements saved.")

                if c_ent2.button("Clear Entitlements", key="clear_entitlements_btn", use_container_width=True):
                    clear_user_entitlements(selected_email)
                    log_action(current_user.get("id"), current_user.get("email", ""), "entitlements_clear", {"user_email": selected_email})
                    track_product_event(
                        current_user.get("id"),
                        current_user.get("email", ""),
                        "entitlements_clear",
                        {"user_email": selected_email},
                        role=current_role,
                        session_id=st.session_state.get("analytics_session_id"),
                    )
                    st.success("Entitlements cleared.")

                st.markdown("**Effective policy preview**")
                st.json(get_effective_access_policy(selected_user.get("role"), user_email=selected_email))
            else:
                st.info("No users available yet.")

            st.divider()
            st.markdown("#### Audit Export")
            c_a1, c_a2 = st.columns(2)
            action_filter = c_a1.text_input("Action filter (optional)", key="audit_action_filter")
            audit_limit = c_a2.slider("Audit rows", min_value=50, max_value=5000, value=500, step=50, key="audit_limit_slider")
            audit_rows = read_audit_entries(limit=int(audit_limit), action=action_filter.strip() or None)
            if audit_rows:
                audit_df = pd.DataFrame(audit_rows)[["ts", "user_email", "action", "details"]]
                st.dataframe(audit_df, use_container_width=True, hide_index=True)
                audit_csv = export_audit_entries_csv(audit_rows)
                audit_download_clicked = st.download_button(
                    "Download Audit CSV",
                    data=audit_csv,
                    file_name=f"audit_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key="audit_export_btn",
                )
                if audit_download_clicked:
                    track_product_event(
                        current_user.get("id"),
                        current_user.get("email", ""),
                        "audit_export",
                        {"rows": int(len(audit_rows))},
                        role=current_role,
                        session_id=st.session_state.get("analytics_session_id"),
                    )
            else:
                st.caption("No audit rows matching current filter.")

        with tab_product:
            st.markdown("### Product Analytics")
            window_days = st.slider("Analysis window (days)", min_value=7, max_value=180, value=30, step=1, key="product_window_days")
            snapshot = get_product_analytics_snapshot(days=int(window_days))

            funnel = snapshot.get("funnel", [])
            feature_adoption = snapshot.get("feature_adoption", [])
            page_engagement = snapshot.get("page_engagement", [])
            dropoff_bundle = snapshot.get("dropoffs", {})
            dropoffs = dropoff_bundle.get("dropoffs", [])
            users_stuck = dropoff_bundle.get("users_stuck", [])

            if funnel:
                funnel_df = pd.DataFrame(funnel)
                c_p1, c_p2, c_p3 = st.columns(3)
                c_p1.metric("Login Users", int(funnel_df.loc[funnel_df["stage"] == "login", "users"].iloc[0]) if "login" in funnel_df["stage"].values else 0)
                c_p2.metric(
                    "Activation to Pipeline",
                    f"{float(funnel_df.loc[funnel_df['stage'] == 'pipeline_executed', 'conversion_pct'].iloc[0]):.1f}%"
                    if "pipeline_executed" in funnel_df["stage"].values
                    else "0.0%",
                )
                c_p3.metric(
                    "Dashboard Reach",
                    f"{float(funnel_df.loc[funnel_df['stage'] == 'dashboard_viewed', 'conversion_pct'].iloc[0]):.1f}%"
                    if "dashboard_viewed" in funnel_df["stage"].values
                    else "0.0%",
                )

                st.markdown("#### Activation Funnel")
                st.dataframe(funnel_df, use_container_width=True, hide_index=True)
            else:
                st.info("No product events captured in selected window.")

            st.divider()
            c_p4, c_p5 = st.columns(2)
            with c_p4:
                st.markdown("#### Feature Adoption")
                if feature_adoption:
                    st.dataframe(pd.DataFrame(feature_adoption), use_container_width=True, hide_index=True)
                else:
                    st.caption("No feature adoption events yet.")

            with c_p5:
                st.markdown("#### Page Engagement")
                if page_engagement:
                    st.dataframe(pd.DataFrame(page_engagement), use_container_width=True, hide_index=True)
                else:
                    st.caption("No page view events yet.")

            st.divider()
            st.markdown("#### Journey Drop-offs")
            if dropoffs:
                st.dataframe(pd.DataFrame(dropoffs), use_container_width=True, hide_index=True)
            else:
                st.caption("No drop-off data yet.")

            if users_stuck:
                st.markdown("#### Users Stuck Before Pipeline")
                st.dataframe(pd.DataFrame({"user_email": users_stuck}), use_container_width=True, hide_index=True)

        with tab_system:
            st.markdown("<h3>System Integrity</h3>", unsafe_allow_html=True)
            fingerprints = semantic.knowledge_base.get("file_fingerprints", {})
            if fingerprints:
                for f_id, data in fingerprints.items():
                    with st.expander(f"📁 {data.get('name', 'Known Data Stream')} ({f_id[:8]})"):
                        st.json(data)
                        if st.button("Forget this file", key=f"forget_{f_id}"):
                            # 1. Remove from metadata
                            if f_id in semantic.knowledge_base["file_fingerprints"]:
                                del semantic.knowledge_base["file_fingerprints"][f_id]
                            
                            # 2. Remove from training history (Enables re-training)
                            if "auto_trained_files" in semantic.knowledge_base:
                                if f_id in semantic.knowledge_base["auto_trained_files"]:
                                    semantic.knowledge_base["auto_trained_files"].remove(f_id)
                                    
                            semantic._save_knowledge()
                            st.rerun()
            else:
                st.info("No data streams fingerprinted yet.")
            
            st.divider()
            if st.button("🗑️ " + t("clear_kb", lang), type="primary", use_container_width=True):
                semantic._reset_kb()
                st.success("Knowledge Base Cleared!")
                st.rerun()

    else:
         st.warning(t("clean_first", lang))
         
# ============================================
# PAGE: RESEARCH LAB 🧬
# ============================================
elif page == t("page_research", lang):
    render_research_page(lang=lang)

st.divider()
st.caption("Data Decision Engine V2 • Local Execution")

"""
Data Decision Engine V2 - Refactored Entry Point
"""
# ruff: noqa: E402

# Standard library imports
import os
import sys

# Ensure modules path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import centralized core module
from modules.core import (
    # Core
    st, pd, np, plt, sns, px, go, stats,
    os, json, secrets, datetime, timedelta, ThreadPoolExecutor,
    # Streamlit components
    components, BytesIO,
    # Core modules
    DataCleaner, AIConsultant, DataGovernance, SemanticLayer,
    InsightEngine, AIConfig, DataProfiler, DashboardEngine,
    CorrelationEngine, RuleBasedArchitect,
    # UI
    apply_theme, render_ai_insight, render_cyber_stepper,
    render_login_page, render_floating_ai_nexus,
    # Auth
    init_auth_state, authenticate, login_user, logout_user,
    is_authenticated, get_current_role, get_allowed_pages,
    authenticate_sso_token, provision_scim_users,
    get_effective_access_policy, is_sso_enforced,
    get_login_guard_state, get_login_security_summary,
    clear_login_lock, log_action,
    # Features
    t, LANGUAGES, DataComparisonEngine, BusinessLogicAuditor,
    create_chatbot, BackgroundTrainer, ModerationEngine,
    get_connector, MAX_ROWS, MAX_COLUMNS,
    handle_error, validate_sql_single_statement, validate_url_basic,
    get_next_best_action, detect_domain, get_proactive_warnings,
    discover_relationships, cache, summarize_dataset,
    build_preaggregated_extract, system_metrics, health_checker,
    job_queue, operations_dashboard, calculate_go_live_readiness,
    export_go_live_report_json, run_startup_checks,
    get_pack_title, get_pack_rules, resolve_pack_from_domain,
    compute_pack_kpis, generate_pack_alerts, apply_domain_pack,
    load_user_settings, track_product_event, read_audit_entries,
    get_product_analytics_snapshot,
    # Page renderers
    render_forecasting_page, render_research_page, render_settings_page,
    # Logger
    logger
)

# Import new page modules
from modules.pages.pipeline_page import render_pipeline_page
from modules.pages.semantic_page import render_semantic_page
from modules.pages.dashboard_page import render_dashboard_page
from modules.pages.admin_page import render_admin_page

# ============================================
# PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="Data Decision Engine V2",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================
# DESIGN SYSTEM — Single Source (assets/style.css)
# ============================================
try:
    with open("assets/style.css", encoding="utf-8") as _css_file:
        st.markdown(f"<style>{_css_file.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass


# ============================================
# SESSION STATE INITIALIZATION
# ============================================
def _init_session_state():
    """Initialize all session state variables."""
    defaults = {
        'theme': 'dark',
        'cleaned_data': None,
        'cleaning_logs': None,
        'ai_blueprint': None,
        'api_key': os.environ.get("DDE_API_KEY", "") or os.environ.get("API_KEY", ""),
        'file_fingerprint': None,
        'language': 'en',
        'raw_data_backup': None,
        'refresh_schedule': {
            "enabled": False,
            "interval_minutes": 30,
            "row_change_alert_pct": 25.0,
            "null_change_alert_pct": 10.0,
            "last_run": None,
            "next_run": None,
        },
        'refresh_alerts': [],
        'template_selected': "retail",
        'perf_executor': ThreadPoolExecutor(max_workers=1),
        'perf_extract_future': None,
        'perf_extract_df': None,
        'perf_extract_meta': {},
        'perf_extract_status': "idle",
        'perf_extract_cache_key': None,
        'last_tracked_page': None,
        'analytics_session_id': secrets.token_hex(8),
        'selected_domain_pack': "generic",
        'settings_loaded_for': None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    # Always enforce dark mode
    st.session_state['theme'] = 'dark'


_init_session_state()


# ============================================
# CACHING WRAPPERS
# ============================================
@st.cache_data(show_spinner=False, ttl=3600, max_entries=20)
def run_pipeline_cached(df, mode, impute_strategy, advanced_options=None, lang="en"):
    """Cached wrapper for the expensive cleaning pipeline."""
    temp_cleaner = DataCleaner()
    df_res = temp_cleaner.full_pipeline(
        df, mode=mode, impute_strategy=impute_strategy,
        advanced_options=advanced_options, lang=lang
    )
    logs = temp_cleaner.get_last_cleaning_log()
    ai_insights = temp_cleaner.ai_insights
    memo = getattr(temp_cleaner, 'strategy_memo', "")
    return df_res, logs, ai_insights, memo


@st.cache_data(show_spinner=False, ttl=3600, max_entries=30)
def run_semantic_analysis_cached(df, fingerprint=None):
    """Cached wrapper for semantic analysis."""
    temp_sem = SemanticLayer()
    return temp_sem.analyze_dataset(df, fingerprint=fingerprint)


# ============================================
# REFRESH & SYNC FUNCTIONS
# ============================================
def _is_refresh_supported(source_conf: dict | None) -> bool:
    """Check if data source supports automatic refresh."""
    if not source_conf:
        return False
    return source_conf.get("type") in {"Google Drive", "SQL Server", "Web URL"}


def _fetch_latest_source_df(source_conf: dict | None):
    """Fetch latest data from configured source."""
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


def _rebuild_pipeline_for_current_data(lang="en"):
    """Rebuild data pipeline with current raw data."""
    raw_df = st.session_state.get("raw_data")
    if raw_df is None or raw_df.empty:
        return False

    mode = st.session_state.get("config_mode", "Advanced")
    impute = st.session_state.get("config_impute", "Smart")
    opts = st.session_state.get("config_adv_opts", {})

    df_clean, logs, ai_insights, memo = run_pipeline_cached(
        raw_df, mode, impute, advanced_options=opts, lang=lang
    )

    st.session_state["cleaned_data"] = df_clean
    st.session_state["cleaning_logs"] = logs
    st.session_state["ai_insights"] = ai_insights
    st.session_state["strategy_memo"] = memo

    if df_clean is not None and not df_clean.empty:
        _start_perf_extract_async(df_clean, st.session_state.get("file_fingerprint"), force=False)
    return True


def _append_refresh_alert(severity: str, title: str, message: str):
    """Add a refresh alert to session state."""
    alerts = st.session_state.get("refresh_alerts", [])
    alerts.insert(0, {
        "time": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "severity": severity,
        "title": title,
        "message": message,
    })
    st.session_state["refresh_alerts"] = alerts[:50]


def _synchronize_from_source(trigger: str = "manual", show_feedback: bool = True, lang="en"):
    """Synchronize data from external source."""
    from modules.launchpad import detect_refresh_alerts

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
    st.session_state["file_fingerprint"] = InsightEngine().generate_file_fingerprint(new_df)

    _rebuild_pipeline_for_current_data(lang)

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

    current_user = st.session_state.get('current_user', {})
    current_role = get_current_role()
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
        {"trigger": trigger, "rows": int(len(new_df)), "source_type": source_conf.get("type")},
        role=current_role,
        session_id=st.session_state.get("analytics_session_id"),
    )
    return True, f"Synchronized {len(new_df):,} rows."


def _maybe_run_scheduled_refresh(lang="en"):
    """Run scheduled refresh if enabled and due."""
    from modules.launchpad import detect_refresh_alerts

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
        ok, msg = _synchronize_from_source(trigger="scheduled", show_feedback=False, lang=lang)
        if ok:
            st.toast("✅ Scheduled refresh completed.")
        else:
            _append_refresh_alert("error", "Scheduled refresh failed", msg)
            st.toast("❌ Scheduled refresh failed.")


# ============================================
# PERFORMANCE OPTIMIZATION
# ============================================
def _build_perf_cache_key(df: pd.DataFrame, fingerprint: str | None) -> dict:
    """Stable cache key for optimized extracts."""
    return {
        "fingerprint": fingerprint or "unknown",
        "rows": int(len(df)) if df is not None else 0,
        "cols": int(len(df.columns)) if df is not None else 0,
    }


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


def _get_dashboard_render_df(df: pd.DataFrame) -> pd.DataFrame:
    """Return optimized extract when available for large datasets; fallback to original dataframe."""
    if df is None or df.empty:
        return df
    summary = summarize_dataset(df)
    if summary["tier"] != "large":
        return df
    status = st.session_state.get("perf_extract_status")
    if status == "ready" and st.session_state.get("perf_extract_df") is not None:
        return st.session_state["perf_extract_df"]
    return df


# ============================================
# HEALTH SNAPSHOT
# ============================================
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


# ============================================
# UI HELPERS
# ============================================
def _render_next_best_action(suggestion, page_key_map, available_pages, lang):
    """Render the next best action suggestion card."""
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
# SIDEBAR COMPONENTS
# ============================================
def _render_sidebar_header():
    """Render the branded sidebar header."""
    st.markdown("""
    <div style="text-align:center; padding:0.5rem 0 0.75rem;">
        <div style="display:inline-flex; align-items:center; justify-content:center;
                    width:48px; height:48px; border-radius:14px;
                    background:linear-gradient(135deg,#3b82f6 0%,#8b5cf6 100%);
                    box-shadow:0 4px 16px rgba(59,130,246,0.35); margin-bottom:0.5rem;">
            <span style="font-size:1.5rem;">🚀</span>
        </div>
        <div style="font-size:1.05rem; font-weight:700; color:#f1f5f9;
                    letter-spacing:-0.01em;">DDE V2</div>
        <div style="font-size:0.7rem; color:#64748b; margin-top:2px;">Data Decision Engine</div>
    </div>
    """, unsafe_allow_html=True)


def _render_language_selector(lang):
    """Render language selector in sidebar."""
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
    st.caption("🌙 الوضع الغامق مفعل (Dark Mode active)")
    st.session_state['theme'] = 'dark'

    if selected_lang != st.session_state['language']:
        st.session_state['language'] = selected_lang
        st.rerun()

    return selected_lang


def _render_startup_checks(project_root):
    """Render startup checks status."""
    startup_report = run_startup_checks(project_root=project_root)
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


def _render_onboarding(current_user, current_role, lang, _rebuild_pipeline_for_current_data):
    """Render quick onboarding section."""
    from modules.launchpad import summarize_onboarding_status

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
                    if _rebuild_pipeline_for_current_data(lang):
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


def _render_data_source_controls(current_user, current_role, lang):
    """Render data source controls in sidebar."""
    st.markdown("#### 📊 Data Source")

    source_options = [
        "📁 Upload File (CSV, Excel, Parquet, JSON)",
        "☁️ Google Drive",
        "🌐 Web Scraper",
        "🛢️ SQL Server",
        "📄 PDF Document"
    ]
    source_type = st.selectbox("Select Data Source", source_options, key="sidebar_source_type")

    raw_df = None

    if "📁" in source_type:
        uploaded_file = st.file_uploader("Choose file", type=['csv', 'xlsx', 'parquet', 'json', 'tsv', 'txt'], key="sidebar_file_upload")
        if uploaded_file:
            try:
                file_ext = uploaded_file.name.split('.')[-1].lower() if '.' in uploaded_file.name else ''
                if file_ext == 'parquet':
                    raw_df = pd.read_parquet(uploaded_file)
                elif file_ext == 'json':
                    raw_df = pd.read_json(uploaded_file)
                elif file_ext in ['xls', 'xlsx']:
                    raw_df = pd.read_excel(uploaded_file)
                elif file_ext in ['tsv', 'txt']:
                    try:
                        raw_df = pd.read_csv(uploaded_file, sep='\t')
                    except Exception:
                        uploaded_file.seek(0)
                        raw_df = pd.read_csv(uploaded_file, sep=None, engine='python')
                else:
                    uploaded_file.seek(0)
                    raw_df = pd.read_csv(uploaded_file)
            except Exception as e:
                st.error(f"Failed to load file: {e}")

    elif "☁️" in source_type:
        g_url = st.text_input("Google Drive Link", key="sidebar_gdrive_url")
        if st.button("📥 Load from Drive", key="sidebar_load_drive"):
            if g_url and validate_url_basic(g_url):
                try:
                    connector = get_connector("Google Drive")
                    with st.spinner("Downloading..."):
                        raw_df = connector.fetch_data(g_url)
                    if raw_df is not None:
                        st.success(f"✅ Loaded {len(raw_df)} rows")
                except Exception as e:
                    st.error(f"Failed: {e}")
            else:
                st.warning("Enter a valid Google Drive link")

    elif "🌐" in source_type:
        web_url = st.text_input("Website URL", key="sidebar_web_url")
        if st.button("🕸️ Scrape Data", key="sidebar_scrape_web"):
            if web_url and validate_url_basic(web_url):
                try:
                    connector = get_connector("Web URL (Scraper)")
                    raw_df = connector.fetch_data(web_url)
                    if raw_df is not None:
                        st.success(f"✅ Captured {len(raw_df)} rows")
                except Exception as e:
                    st.error(f"Failed: {e}")
            else:
                st.warning("Enter a valid URL")

    elif "🛢️" in source_type:
        s_server = st.text_input("Server", key="sidebar_sql_server")
        s_db = st.text_input("Database", key="sidebar_sql_db")
        s_query = st.text_area("SQL Query", value="SELECT * FROM table", key="sidebar_sql_query")
        s_user = st.text_input("Username", key="sidebar_sql_user")
        s_pass = st.text_input("Password", type="password", key="sidebar_sql_pass")

        if st.button("🔌 Connect & Query", key="sidebar_sql_connect"):
            if s_server and s_db and s_query:
                if validate_sql_single_statement(s_query):
                    try:
                        connector = get_connector("SQL Server")
                        raw_df = connector.fetch_data(s_server, s_db, s_query, s_user, s_pass)
                        if raw_df is not None:
                            st.success(f"✅ Loaded {len(raw_df)} rows")
                    except Exception as e:
                        st.error(f"Failed: {e}")
                else:
                    st.error("Invalid SQL query")
            else:
                st.warning("Fill all required fields")

    # Process valid data
    if raw_df is not None and not raw_df.empty:
        if len(raw_df) > MAX_ROWS:
            st.error(f"Too many rows: {len(raw_df):,} > {MAX_ROWS:,}")
        elif len(raw_df.columns) > MAX_COLUMNS:
            st.error(f"Too many columns: {len(raw_df.columns)} > {MAX_COLUMNS}")
        else:
            st.session_state['raw_data'] = raw_df
            st.session_state['raw_data_backup'] = raw_df.copy()
            st.session_state['file_fingerprint'] = InsightEngine().generate_file_fingerprint(raw_df)

            # Track event
            track_product_event(
                current_user.get("id"),
                current_user.get("email", ""),
                "data_loaded",
                {"rows": int(len(raw_df)), "columns": int(len(raw_df.columns))},
                role=current_role,
                session_id=st.session_state.get("analytics_session_id"),
            )

            st.success(f"✅ Data loaded: {len(raw_df):,} rows × {len(raw_df.columns)} columns")

            # Auto-process for manager/employee
            if current_role in ['manager', 'employee']:
                with st.spinner("Auto-processing..."):
                    cleaner = DataCleaner()
                    cleaned_df = cleaner.full_pipeline(raw_df.copy(), role=current_role, lang=lang)
                    if cleaned_df is not None:
                        st.session_state['cleaned_data'] = cleaned_df
                        st.session_state['file_approved'] = True
                        try:
                            st.session_state['cleaning_logs'] = cleaner.get_last_cleaning_log()
                        except Exception:
                            pass
                        st.success("Auto-processing complete! Go to Dashboard.")


# ============================================
# MAIN APP
# ============================================
def main():
    """Main application entry point."""

    # ============================================
    # AUTHENTICATION GUARD
    # ============================================
    init_auth_state()

    if not is_authenticated():
        _render_login_page()
        st.stop()

    # ============================================
    # AUTHENTICATED USER CONTEXT
    # ============================================
    current_role = get_current_role()
    current_user = st.session_state.get('current_user', {})
    user_email = current_user.get("email", "")

    # Load user settings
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

    # ============================================
    # INIT MODULES
    # ============================================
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

    comparison_engine = DataComparisonEngine()
    logic_auditor = BusinessLogicAuditor()

    # Background Training Lab
    if 'bg_trainer' not in st.session_state:
        st.session_state['bg_trainer'] = BackgroundTrainer(semantic)
    if 'moderator' not in st.session_state:
        st.session_state['moderator'] = ModerationEngine(semantic)

    bg_trainer = st.session_state['bg_trainer']
    moderator = st.session_state['moderator']

    lang = st.session_state.get('language', 'en')

    # Initialize API if key exists
    if st.session_state['api_key']:
        ai_config.initialize(st.session_state['api_key'])

    # ============================================
    # HEADER
    # ============================================
    _render_app_header(current_user, current_role, lang)

    # Apply RTL direction for Arabic
    if lang == "ar":
        st.markdown("""
        <style>
        .stApp { direction: rtl; }
        .stMarkdown, .stText { text-align: right; }
        </style>
        """, unsafe_allow_html=True)

    # ============================================
    # POLL BACKGROUND JOBS
    # ============================================
    _poll_perf_extract_job()
    if st.session_state.get("cleaned_data") is not None:
        _start_perf_extract_async(
            st.session_state.get("cleaned_data"),
            st.session_state.get("file_fingerprint"),
            force=False
        )

    _maybe_run_scheduled_refresh(lang)

    # ============================================
    # SIDEBAR
    # ============================================
    with st.sidebar:
        _render_sidebar_header()
        lang = _render_language_selector(lang)
        _render_startup_checks(os.getcwd())
        st.divider()
        _render_data_source_controls(current_user, current_role, lang)
        st.divider()
        _render_onboarding(current_user, current_role, lang, _rebuild_pipeline_for_current_data)

        # Logout button
        st.divider()
        if st.button("🚪 Logout", use_container_width=True, key="sidebar_logout"):
            logout_user()
            st.rerun()

    # ============================================
    # NAVIGATION
    # ============================================
    page_titles = {
        "page_pipeline": "🔬 Data Pipeline",
        "page_semantic": "📊 Insights Hub",
        "page_dashboard": "📈 Dashboard",
        "page_forecasting": "🔮 Forecasting",
        "page_research": "🧪 Research Lab",
        "page_settings": "⚙️ Settings",
        "page_admin": "🛠️ Admin Control",
    }

    # Filter by role permissions
    available_pages = []
    page_key_map = {}
    for key, title in page_titles.items():
        title_translated = t(key, lang)
        if title_translated in allowed_pages:
            available_pages.append(title_translated)
            page_key_map[key.replace("page_", "")] = (key, title_translated)

    # Navigation tabs
    if available_pages:
        page = st.tabs(available_pages)
        page = dict(zip(available_pages, page))
    else:
        st.error("No pages available for your role.")
        st.stop()

    # Get current page key
    current_page_key = None
    for p in available_pages:
        # Determine which tab is currently active by checking session state or use first
        pass

    # For simplicity, render all pages (Streamlit handles tab visibility)
    # Note: In practice, you'd track which tab is active

    # ============================================
    # PAGE: DATA PIPELINE
    # ============================================
    pipeline_title = t("page_pipeline", lang)
    if pipeline_title in available_pages:
        with page[pipeline_title]:
            render_pipeline_page(
                current_user=current_user,
                current_role=current_role,
                lang=lang,
                available_pages=available_pages,
                page_key_map=page_key_map,
                cleaner=cleaner,
                governance=governance,
                comparison_engine=comparison_engine,
                logic_auditor=logic_auditor,
                semantic=semantic,
                intelligence=intelligence,
                next_action=get_next_best_action(
                    "data_lab",
                    st.session_state.get("cleaned_data") is not None,
                    st.session_state.get("ai_blueprint") is not None,
                    st.session_state.get("file_approved", False),
                    current_role,
                    lang
                ),
                _render_next_best_action=_render_next_best_action,
                run_pipeline_cached=run_pipeline_cached,
                _rebuild_pipeline_for_current_data=lambda: _rebuild_pipeline_for_current_data(lang)
            )

    # ============================================
    # PAGE: INSIGHTS HUB (SEMANTIC)
    # ============================================
    semantic_title = t("page_semantic", lang)
    if semantic_title in available_pages:
        with page[semantic_title]:
            render_semantic_page(
                current_user=current_user,
                current_role=current_role,
                lang=lang,
                available_pages=available_pages,
                page_key_map=page_key_map,
                dash_engine=dash_engine,
                semantic=semantic,
                intelligence=intelligence,
                next_action=get_next_best_action(
                    "insights_hub",
                    st.session_state.get("cleaned_data") is not None,
                    st.session_state.get("ai_blueprint") is not None,
                    st.session_state.get("file_approved", False),
                    current_role,
                    lang
                ),
                _render_next_best_action=_render_next_best_action,
                run_semantic_analysis_cached=run_semantic_analysis_cached
            )

    # ============================================
    # PAGE: DASHBOARD
    # ============================================
    dashboard_title = t("page_dashboard", lang)
    if dashboard_title in available_pages:
        with page[dashboard_title]:
            render_dashboard_page(
                current_user=current_user,
                current_role=current_role,
                lang=lang,
                available_pages=available_pages,
                page_key_map=page_key_map,
                dash_engine=dash_engine,
                intelligence=intelligence,
                architect=architect,
                semantic=semantic,
                next_action=get_next_best_action(
                    "dashboard",
                    st.session_state.get("cleaned_data") is not None,
                    st.session_state.get("ai_blueprint") is not None,
                    st.session_state.get("file_approved", False),
                    current_role,
                    lang
                ),
                _render_next_best_action=_render_next_best_action,
                run_semantic_analysis_cached=run_semantic_analysis_cached,
                _get_dashboard_render_df=_get_dashboard_render_df,
                _start_perf_extract_async=_start_perf_extract_async
            )

    # ============================================
    # PAGE: FORECASTING
    # ============================================
    forecasting_title = t("page_forecasting", lang)
    if forecasting_title in available_pages:
        with page[forecasting_title]:
            render_forecasting_page(current_role=current_role, lang=lang)

    # ============================================
    # PAGE: RESEARCH
    # ============================================
    research_title = t("page_research", lang)
    if research_title in available_pages:
        with page[research_title]:
            render_research_page(current_role=current_role, lang=lang)

    # ============================================
    # PAGE: SETTINGS
    # ============================================
    settings_title = t("page_settings", lang)
    if settings_title in available_pages:
        with page[settings_title]:
            render_settings_page(current_user=current_user, ai_config=ai_config, lang=lang)

    # ============================================
    # PAGE: ADMIN
    # ============================================
    admin_title = t("page_admin", lang)
    if admin_title in available_pages:
        with page[admin_title]:
            render_admin_page(
                current_user=current_user,
                current_role=current_role,
                lang=lang,
                semantic=semantic,
                bg_trainer=bg_trainer,
                moderator=moderator,
                architect=architect,
                job_queue=job_queue,
                operations_dashboard=operations_dashboard,
                system_metrics=system_metrics,
                health_checker=health_checker,
                cache=cache,
                _collect_platform_health_snapshot=_collect_platform_health_snapshot,
                _synchronize_from_source=lambda t="manual", s=True: _synchronize_from_source(t, s, lang),
                _is_refresh_supported=_is_refresh_supported
            )

    # ============================================
    # FLOATING AI NEXUS (CHATBOT)
    # ============================================
    chatbot_instance = None
    if 'cleaned_data' in st.session_state and st.session_state['cleaned_data'] is not None:
        if 'chatbot' not in st.session_state:
            logs = st.session_state.get('cleaning_logs', [])
            st.session_state['chatbot'] = create_chatbot(ai_config, st.session_state['cleaned_data'], logs)
        chatbot_instance = st.session_state['chatbot']

    render_floating_ai_nexus("general", chatbot_instance=chatbot_instance, lang=lang)


def _render_login_page():
    """Render the login page."""
    email, password, submit = render_login_page()
    sso_enforced = is_sso_enforced()

    st.markdown("### Enterprise SSO")
    st.caption("Paste enterprise ID token (OIDC/JWT) then sign in via SSO.")
    sso_token = st.text_area("SSO Token", key="login_sso_token", height=100)
    sso_submit = st.button("🔐 Sign in with SSO", key="sso_signin_btn", use_container_width=True)

    if submit:
        _handle_login(email, password, sso_enforced)

    if sso_submit:
        _handle_sso_login(sso_token)


def _handle_login(email, password, sso_enforced):
    """Handle traditional login."""
    normalized_email = (email or "").strip().lower()
    login_guard = get_login_guard_state(normalized_email) if normalized_email else {}

    if sso_enforced:
        st.warning("Enterprise policy requires SSO login.")
        return

    if not normalized_email or not password:
        st.warning("⚠️ Please enter email and password")
        return

    if login_guard.get("blocked"):
        remaining_min = max(1, int((int(login_guard.get("remaining_seconds", 0)) + 59) / 60))
        st.error(f"❌ Account temporarily locked. Try again in {remaining_min} minute(s).")
        return

    user = authenticate(normalized_email, password)
    if user:
        login_user(user)
        log_action(user.get("id"), user.get("email", ""), "login")
        track_product_event(user.get("id"), user.get("email", ""), "login_success", {"auth_source": "password"}, role=user.get("role"))
        st.rerun()
    else:
        lock_state = get_login_guard_state(normalized_email)
        failed_attempts = int(lock_state.get("failed_attempts", 0))
        max_attempts = int(lock_state.get("max_attempts", 5))
        attempts_left = max(0, max_attempts - failed_attempts)

        if lock_state.get("blocked"):
            remaining_min = max(1, int((int(lock_state.get("remaining_seconds", 0)) + 59) / 60))
            st.error(f"❌ Account locked after repeated failures. Try again in {remaining_min} minute(s).")
        else:
            st.error(f"❌ Invalid email or password (remaining attempts: {attempts_left})")


def _handle_sso_login(sso_token):
    """Handle SSO login."""
    sso_user = authenticate_sso_token(sso_token)
    if sso_user:
        login_user(sso_user)
        log_action(sso_user.get("id"), sso_user.get("email", ""), "sso_login")
        track_product_event(
            sso_user.get("id"),
            sso_user.get("email", ""),
            "sso_login",
            {"auth_source": "sso", "provider": sso_user.get("sso_provider")},
            role=sso_user.get("role")
        )
        st.rerun()
    else:
        st.error("❌ Invalid SSO token or enterprise SSO is not configured correctly.")


def _render_app_header(current_user, current_role, lang):
    """Render the main application header."""
    st.markdown(f"""
    <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0.75rem; margin-bottom:0.5rem;">
        <div>
            <h1 style="margin:0; font-size:1.85rem; font-weight:800;
                       background:linear-gradient(135deg,#3b82f6 0%,#8b5cf6 50%,#ec4899 100%);
                       -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;">
                {t("app_title", lang)}
            </h1>
            <p style="margin:0.25rem 0 0; font-size:0.88rem; color:#94a3b8;">
                {t('app_subtitle', lang)}
            </p>
        </div>
        <div style="display:flex; align-items:center; gap:0.6rem;">
            <div style="background:rgba(59,130,246,0.12); border:1px solid rgba(59,130,246,0.3);
                        border-radius:20px; padding:0.35rem 0.85rem; font-size:0.78rem; color:#94a3b8;">
                👤 {current_user.get('display_name', 'User')}
                <span style="color:#3b82f6; font-weight:600;">· {current_role.title()}</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================
# ENTRY POINT
# ============================================
if __name__ == "__main__":
    main()

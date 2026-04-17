"""
Product Analytics Module
Tracks product usage and computes activation/adoption analytics.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
EVENTS_FILE = os.path.join(DATA_DIR, "product_events.jsonl")


def _ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def track_product_event(
    user_id: Any,
    user_email: str,
    event: str,
    properties: Optional[Dict[str, Any]] = None,
    role: Optional[str] = None,
    session_id: Optional[str] = None,
):
    """Append a product analytics event."""
    try:
        _ensure_dir()
        payload = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "user_id": str(user_id) if user_id is not None else "",
            "user_email": (user_email or "")[:120].lower(),
            "event": str(event).strip(),
            "role": role or "",
            "session_id": session_id or "",
            "properties": properties or {},
        }
        with open(EVENTS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _read_events(days: int = 30) -> List[Dict[str, Any]]:
    if not os.path.exists(EVENTS_FILE):
        return []

    cutoff = datetime.utcnow() - timedelta(days=max(1, int(days)))
    rows: List[Dict[str, Any]] = []
    try:
        with open(EVENTS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except Exception:
                    continue

                ts_raw = item.get("ts", "")
                try:
                    ts = datetime.fromisoformat(ts_raw.replace("Z", ""))
                except Exception:
                    continue
                if ts < cutoff:
                    continue

                item["_ts"] = ts
                rows.append(item)
    except Exception:
        return []
    return rows


def _events_df(days: int = 30) -> pd.DataFrame:
    rows = _read_events(days=days)
    if not rows:
        return pd.DataFrame(columns=["ts", "user_email", "event", "role", "properties"])
    df = pd.DataFrame(rows)
    if "user_email" in df.columns:
        df["user_email"] = df["user_email"].fillna("").astype(str).str.lower()
    return df


def get_activation_funnel(days: int = 30) -> List[Dict[str, Any]]:
    """Unique user funnel for activation journey."""
    df = _events_df(days=days)
    if df.empty:
        return []

    stage_events = [
        ("login", {"login", "login_success", "sso_login"}),
        ("data_connected", {"data_loaded", "template_loaded", "source_synced"}),
        ("pipeline_executed", {"pipeline_run", "smart_setup_run"}),
        ("dashboard_viewed", {"dashboard_view"}),
        ("project_saved", {"project_save"}),
    ]

    result: List[Dict[str, Any]] = []
    for stage, event_set in stage_events:
        users = set(df[df["event"].isin(event_set)]["user_email"])
        users.discard("")
        result.append(
            {
                "stage": stage,
                "users": len(users),
            }
        )
    # Conversion percentages by previous step
    prev = None
    for row in result:
        if prev is None:
            row["conversion_pct"] = 100.0 if row["users"] > 0 else 0.0
        else:
            row["conversion_pct"] = (row["users"] / prev * 100.0) if prev > 0 else 0.0
        prev = row["users"]
    return result


def get_feature_adoption(days: int = 30, top_n: int = 15) -> List[Dict[str, Any]]:
    """Most-used product events/features."""
    df = _events_df(days=days)
    if df.empty:
        return []
    counts = (
        df.groupby("event")["user_email"]
        .nunique()
        .sort_values(ascending=False)
        .head(top_n)
    )
    return [{"event": evt, "active_users": int(cnt)} for evt, cnt in counts.items()]


def get_page_engagement(days: int = 30) -> List[Dict[str, Any]]:
    """Page-level engagement from page_view events."""
    df = _events_df(days=days)
    if df.empty:
        return []

    page_rows = df[df["event"] == "page_view"].copy()
    if page_rows.empty:
        return []

    def _extract_page(props: Any) -> str:
        if isinstance(props, dict):
            return str(props.get("page", "unknown"))
        return "unknown"

    page_rows["page"] = page_rows["properties"].apply(_extract_page)
    grouped = (
        page_rows.groupby("page")["user_email"]
        .nunique()
        .sort_values(ascending=False)
    )
    return [{"page": page, "active_users": int(cnt)} for page, cnt in grouped.items()]


def get_activation_dropoffs(days: int = 30) -> Dict[str, Any]:
    """Identify users who dropped between funnel milestones."""
    df = _events_df(days=days)
    if df.empty:
        return {"dropoffs": [], "users_stuck": []}

    users_login = set(df[df["event"].isin({"login", "login_success", "sso_login"})]["user_email"]) - {""}
    users_data = set(df[df["event"].isin({"data_loaded", "template_loaded", "source_synced"})]["user_email"]) - {""}
    users_pipeline = set(df[df["event"].isin({"pipeline_run", "smart_setup_run"})]["user_email"]) - {""}
    users_dash = set(df[df["event"].isin({"dashboard_view"})]["user_email"]) - {""}

    dropoffs = [
        {"step": "login -> data_connected", "count": len(users_login - users_data)},
        {"step": "data_connected -> pipeline_executed", "count": len(users_data - users_pipeline)},
        {"step": "pipeline_executed -> dashboard_viewed", "count": len(users_pipeline - users_dash)},
    ]

    users_stuck = sorted(list(users_data - users_pipeline))[:50]
    return {"dropoffs": dropoffs, "users_stuck": users_stuck}


def get_product_analytics_snapshot(days: int = 30) -> Dict[str, Any]:
    """Unified analytics snapshot for admin dashboard."""
    funnel = get_activation_funnel(days=days)
    adoption = get_feature_adoption(days=days)
    page_engagement = get_page_engagement(days=days)
    dropoffs = get_activation_dropoffs(days=days)

    return {
        "window_days": days,
        "funnel": funnel,
        "feature_adoption": adoption,
        "page_engagement": page_engagement,
        "dropoffs": dropoffs,
    }

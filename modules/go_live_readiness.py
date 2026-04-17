"""
Go-Live Readiness Module
Computes a launch readiness score from platform, security, and product signals.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def _build_item(
    *,
    item_id: str,
    area: str,
    check: str,
    critical: bool,
    weight: int,
    status: str,
    value: Any,
    target: str,
    recommendation: str,
) -> Dict[str, Any]:
    status_norm = status if status in {"pass", "warn", "fail"} else "fail"
    if status_norm == "pass":
        score = weight
    elif status_norm == "warn":
        score = int(round(weight * 0.5))
    else:
        score = 0
    return {
        "id": item_id,
        "area": area,
        "check": check,
        "critical": bool(critical),
        "weight": int(weight),
        "status": status_norm,
        "score": int(score),
        "value": value,
        "target": target,
        "recommendation": recommendation,
    }


def calculate_go_live_readiness(
    health_snapshot: Dict[str, Any],
    iam_status: Dict[str, Any],
    product_snapshot: Dict[str, Any],
    audit_rows_count: int,
    security_summary: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute launch readiness score and checklist."""
    system_summary = health_snapshot.get("system_summary", {}) if isinstance(health_snapshot, dict) else {}
    health_checks = health_snapshot.get("health_checks", {}) if isinstance(health_snapshot, dict) else {}
    queue_stats = health_snapshot.get("queue_stats", {}) if isinstance(health_snapshot, dict) else {}
    refresh_state = health_snapshot.get("refresh", {}) if isinstance(health_snapshot, dict) else {}

    funnel_rows = product_snapshot.get("funnel", []) if isinstance(product_snapshot, dict) else []
    funnel_map = {}
    if isinstance(funnel_rows, list):
        for row in funnel_rows:
            if isinstance(row, dict):
                funnel_map[str(row.get("stage", ""))] = _safe_int(row.get("users"), 0)

    login_users = funnel_map.get("login", 0)
    pipeline_users = funnel_map.get("pipeline_executed", 0)

    blocked_accounts = _safe_int(security_summary.get("blocked_accounts"), 0) if isinstance(security_summary, dict) else 0

    items: List[Dict[str, Any]] = []
    items.append(
        _build_item(
            item_id="system_health",
            area="reliability",
            check="System status healthy",
            critical=True,
            weight=15,
            status="pass" if str(system_summary.get("status", "")).lower() == "healthy" else "fail",
            value=str(system_summary.get("status", "unknown")).lower(),
            target="healthy",
            recommendation="Stabilize CPU/memory/disk usage and clear runtime errors.",
        )
    )
    items.append(
        _build_item(
            item_id="component_health_checks",
            area="reliability",
            check="Component health checks passing",
            critical=True,
            weight=15,
            status="pass" if str(health_checks.get("overall_status", "")).lower() == "healthy" else "fail",
            value=str(health_checks.get("overall_status", "unknown")).lower(),
            target="healthy",
            recommendation="Fix failing health checks before launch.",
        )
    )

    queue_success = _safe_float(queue_stats.get("success_rate"), 0.0)
    queue_status = "pass" if queue_success >= 0.95 else ("warn" if queue_success >= 0.85 else "fail")
    items.append(
        _build_item(
            item_id="queue_success_rate",
            area="operations",
            check="Queue success rate (24h)",
            critical=True,
            weight=10,
            status=queue_status,
            value=round(queue_success, 4),
            target=">= 0.95",
            recommendation="Improve pipeline reliability and retry handling.",
        )
    )

    refresh_alerts = _safe_int(refresh_state.get("alerts_count"), 0)
    refresh_status = "pass" if refresh_alerts <= 3 else ("warn" if refresh_alerts <= 8 else "fail")
    items.append(
        _build_item(
            item_id="refresh_alert_volume",
            area="operations",
            check="Refresh alerts are controlled",
            critical=False,
            weight=8,
            status=refresh_status,
            value=refresh_alerts,
            target="<= 3 alerts",
            recommendation="Tune refresh thresholds and data source stability.",
        )
    )

    sso_configured = bool(iam_status.get("sso_configured")) if isinstance(iam_status, dict) else False
    items.append(
        _build_item(
            item_id="sso_configured",
            area="security",
            check="SSO configured",
            critical=True,
            weight=12,
            status="pass" if sso_configured else "fail",
            value=sso_configured,
            target="true",
            recommendation="Configure enterprise SSO secret/issuer/audience.",
        )
    )

    sso_enforced = bool(iam_status.get("sso_enforced")) if isinstance(iam_status, dict) else False
    items.append(
        _build_item(
            item_id="sso_enforced",
            area="security",
            check="SSO enforcement for enterprise tenants",
            critical=False,
            weight=8,
            status="pass" if sso_enforced else "warn",
            value=sso_enforced,
            target="true (recommended)",
            recommendation="Enable SSO enforcement for production enterprise accounts.",
        )
    )

    scim_ready = bool(iam_status.get("scim_ready")) if isinstance(iam_status, dict) else False
    items.append(
        _build_item(
            item_id="scim_ready",
            area="security",
            check="SCIM provisioning enabled",
            critical=False,
            weight=6,
            status="pass" if scim_ready else "warn",
            value=scim_ready,
            target="true",
            recommendation="Enable SCIM automation for enterprise onboarding/offboarding.",
        )
    )

    audit_count = max(0, _safe_int(audit_rows_count, 0))
    audit_status = "pass" if audit_count >= 10 else ("warn" if audit_count >= 3 else "fail")
    items.append(
        _build_item(
            item_id="audit_coverage",
            area="compliance",
            check="Audit trail activity",
            critical=True,
            weight=10,
            status=audit_status,
            value=audit_count,
            target=">= 10 recent events",
            recommendation="Ensure critical user/admin actions are audited.",
        )
    )

    if login_users >= 3 and pipeline_users >= 1:
        product_status = "pass"
    elif login_users >= 1:
        product_status = "warn"
    else:
        product_status = "fail"
    items.append(
        _build_item(
            item_id="activation_signal",
            area="product",
            check="Product activation signals",
            critical=False,
            weight=8,
            status=product_status,
            value={"login_users": login_users, "pipeline_users": pipeline_users},
            target=">= 3 login users and >= 1 pipeline user",
            recommendation="Improve onboarding flow and first-time setup completion.",
        )
    )

    lockout_status = "pass" if blocked_accounts == 0 else ("warn" if blocked_accounts <= 3 else "fail")
    items.append(
        _build_item(
            item_id="lockout_pressure",
            area="security",
            check="Account lockout pressure",
            critical=False,
            weight=8,
            status=lockout_status,
            value=blocked_accounts,
            target="0 blocked accounts",
            recommendation="Review failed logins and unblock legitimate users.",
        )
    )

    max_score = sum(int(item["weight"]) for item in items)
    score = sum(int(item["score"]) for item in items)

    critical_items = [item for item in items if item.get("critical")]
    critical_passed = len([item for item in critical_items if item.get("status") == "pass"])

    category_scores: Dict[str, Dict[str, Any]] = {}
    for item in items:
        area = str(item.get("area", "other"))
        bucket = category_scores.setdefault(area, {"score": 0, "max_score": 0})
        bucket["score"] += int(item.get("score", 0))
        bucket["max_score"] += int(item.get("weight", 0))
    for area in list(category_scores.keys()):
        area_score = category_scores[area]["score"]
        area_max = category_scores[area]["max_score"] or 1
        category_scores[area]["pct"] = round(area_score / area_max * 100.0, 1)

    next_actions = [item["recommendation"] for item in items if item.get("status") != "pass"]
    go_live_ready = critical_passed == len(critical_items) and score >= 75

    return {
        "as_of": datetime.utcnow().isoformat() + "Z",
        "score": int(score),
        "max_score": int(max_score),
        "score_pct": round((score / max_score * 100.0), 1) if max_score > 0 else 0.0,
        "go_live_ready": bool(go_live_ready),
        "critical_passed": int(critical_passed),
        "critical_total": int(len(critical_items)),
        "category_scores": category_scores,
        "items": items,
        "next_actions": next_actions[:8],
    }


def export_go_live_report_json(report: Dict[str, Any]) -> bytes:
    """Serialize go-live report as UTF-8 JSON."""
    return json.dumps(report or {}, ensure_ascii=False, indent=2).encode("utf-8")

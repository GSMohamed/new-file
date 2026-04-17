import json
import os
import sys
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import modules.auth as auth_mod
import modules.audit_log as audit_mod
import modules.product_analytics as pa_mod
import modules.go_live_readiness as gl_mod


def test_entitlements_override_pages_and_features(tmp_path):
    original_file = auth_mod.ENTITLEMENTS_FILE
    auth_mod.ENTITLEMENTS_FILE = str(tmp_path / "entitlements.json")
    try:
        email = "ent_user@example.com"
        auth_mod.set_user_entitlements(
            email,
            {
                "grant_pages": ["command_center"],
                "deny_pages": ["forecasting"],
                "grant_features": ["custom_export"],
                "deny_features": ["pdf_export"],
                "max_export_rows": 12345,
            },
        )
        pages = auth_mod.get_allowed_pages("manager", user_email=email)
        assert "command_center" in pages
        assert "forecasting" not in pages
        assert auth_mod.has_feature("manager", "custom_export", user_email=email) is True
        assert auth_mod.has_feature("manager", "pdf_export", user_email=email) is False
        policy = auth_mod.get_effective_access_policy("manager", user_email=email)
        assert policy["max_export_rows"] == 12345
        auth_mod.clear_user_entitlements(email)
        assert auth_mod.get_user_entitlements(email) == {}
    finally:
        auth_mod.ENTITLEMENTS_FILE = original_file


def test_sso_token_authentication():
    try:
        from jose import jwt
    except Exception:
        pytest.skip("python-jose not available")

    email = f"sso_{uuid.uuid4().hex[:8]}@example.com"
    secret = "unit_test_secret"
    old_secret = os.environ.get("DDE_SSO_JWT_SECRET")
    old_insecure = os.environ.get("DDE_SSO_ALLOW_INSECURE")
    os.environ["DDE_SSO_JWT_SECRET"] = secret
    os.environ["DDE_SSO_ALLOW_INSECURE"] = "false"
    try:
        token = jwt.encode(
            {
                "sub": "u123",
                "email": email,
                "name": "SSO User",
                "role": "analyst",
            },
            secret,
            algorithm="HS256",
        )
        user = auth_mod.authenticate_sso_token(token)
        assert user is not None
        assert user["email"] == email
        assert user["role"] == "analyst"
        assert user.get("auth_source") == "sso"
    finally:
        if old_secret is None:
            os.environ.pop("DDE_SSO_JWT_SECRET", None)
        else:
            os.environ["DDE_SSO_JWT_SECRET"] = old_secret
        if old_insecure is None:
            os.environ.pop("DDE_SSO_ALLOW_INSECURE", None)
        else:
            os.environ["DDE_SSO_ALLOW_INSECURE"] = old_insecure


def test_scim_provisioning_creates_users():
    email = f"scim_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "Resources": [
            {
                "userName": email,
                "displayName": "SCIM User",
                "active": True,
                "roles": [{"value": "manager"}],
            }
        ]
    }
    result = auth_mod.provision_scim_users(payload)
    assert result["processed"] == 1
    assert result["created_or_updated"] == 1
    assert result["errors"] == 0


def test_product_analytics_snapshot(tmp_path):
    original_events = pa_mod.EVENTS_FILE
    pa_mod.EVENTS_FILE = str(tmp_path / "events.jsonl")
    try:
        user = "analytics_user@example.com"
        pa_mod.track_product_event("1", user, "login_success")
        pa_mod.track_product_event("1", user, "data_loaded", {"source_type": "File"})
        pa_mod.track_product_event("1", user, "pipeline_run")
        pa_mod.track_product_event("1", user, "dashboard_view")
        snapshot = pa_mod.get_product_analytics_snapshot(days=7)
        assert snapshot["funnel"]
        assert any(s["stage"] == "dashboard_viewed" and s["users"] >= 1 for s in snapshot["funnel"])
    finally:
        pa_mod.EVENTS_FILE = original_events


def test_audit_read_and_export(tmp_path):
    original_file = audit_mod.AUDIT_FILE
    original_dir = audit_mod.AUDIT_DIR
    audit_mod.AUDIT_DIR = str(tmp_path)
    audit_mod.AUDIT_FILE = str(tmp_path / "audit.jsonl")
    try:
        audit_mod.log_action("u1", "u1@example.com", "test_action", {"k": 1})
        rows = audit_mod.read_audit_entries(limit=20, action="test_action")
        assert len(rows) >= 1
        csv_bytes = audit_mod.export_audit_entries_csv(rows)
        assert b"test_action" in csv_bytes
    finally:
        audit_mod.AUDIT_FILE = original_file
        audit_mod.AUDIT_DIR = original_dir


def test_login_guard_lockout_and_manual_unlock(tmp_path):
    original_security_file = auth_mod.LOGIN_SECURITY_FILE
    old_max_attempts = os.environ.get("DDE_LOGIN_MAX_ATTEMPTS")
    old_lock_minutes = os.environ.get("DDE_LOGIN_LOCK_MINUTES")

    auth_mod.LOGIN_SECURITY_FILE = str(tmp_path / "login_security.json")
    os.environ["DDE_LOGIN_MAX_ATTEMPTS"] = "2"
    os.environ["DDE_LOGIN_LOCK_MINUTES"] = "10"

    email = f"lock_{uuid.uuid4().hex[:8]}@example.com"
    password = "SecurePass#1"
    try:
        auth_mod._upsert_user(email=email, display_name="Lock User", role="analyst", password=password)

        assert auth_mod.authenticate(email, "wrong1") is None
        assert auth_mod.authenticate(email, "wrong2") is None

        state = auth_mod.get_login_guard_state(email)
        assert state["blocked"] is True
        assert state["failed_attempts"] >= 2

        # Account is locked, even correct password should fail until unlock/expiry.
        assert auth_mod.authenticate(email, password) is None

        assert auth_mod.clear_login_lock(email) is True
        state_after = auth_mod.get_login_guard_state(email)
        assert state_after["blocked"] is False
        assert state_after["failed_attempts"] == 0

        user = auth_mod.authenticate(email, password)
        assert user is not None
        assert user["email"] == email
    finally:
        auth_mod.LOGIN_SECURITY_FILE = original_security_file
        if old_max_attempts is None:
            os.environ.pop("DDE_LOGIN_MAX_ATTEMPTS", None)
        else:
            os.environ["DDE_LOGIN_MAX_ATTEMPTS"] = old_max_attempts
        if old_lock_minutes is None:
            os.environ.pop("DDE_LOGIN_LOCK_MINUTES", None)
        else:
            os.environ["DDE_LOGIN_LOCK_MINUTES"] = old_lock_minutes


def test_go_live_readiness_report_generation():
    health_snapshot = {
        "system_summary": {"status": "healthy"},
        "health_checks": {"overall_status": "healthy"},
        "queue_stats": {"success_rate": 0.98},
        "refresh": {"alerts_count": 1},
    }
    iam_status = {"sso_configured": True, "sso_enforced": True, "scim_ready": True}
    product_snapshot = {
        "funnel": [
            {"stage": "login", "users": 6},
            {"stage": "pipeline_executed", "users": 3},
        ]
    }
    security_summary = {"blocked_accounts": 0}

    report = gl_mod.calculate_go_live_readiness(
        health_snapshot=health_snapshot,
        iam_status=iam_status,
        product_snapshot=product_snapshot,
        audit_rows_count=25,
        security_summary=security_summary,
    )
    assert report["score_pct"] > 70
    assert report["critical_passed"] == report["critical_total"]
    assert report["go_live_ready"] is True

    payload = gl_mod.export_go_live_report_json(report)
    assert b"go_live_ready" in payload

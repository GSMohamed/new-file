import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.launchpad import (
    build_template_blueprint,
    detect_refresh_alerts,
    generate_template_dataset,
    summarize_onboarding_status,
)


def test_generate_retail_template_dataset():
    df = generate_template_dataset("retail", rows=120, seed=7)
    assert len(df) == 120
    assert "Revenue" in df.columns
    assert "Order Date" in df.columns


def test_build_blueprint_has_required_views():
    df = generate_template_dataset("finance", rows=90, seed=9)
    blueprint = build_template_blueprint(df, "finance")
    assert "manager_view" in blueprint
    assert "analyst_view" in blueprint
    assert "employee_view" in blueprint
    assert "dashboard_layout" in blueprint
    assert len(blueprint["analyst_view"]["visuals"]) >= 1


def test_detect_refresh_alerts_row_jump():
    prev_df = pd.DataFrame({"a": range(100), "b": range(100)})
    curr_df = pd.DataFrame({"a": range(180), "b": range(180)})
    alerts = detect_refresh_alerts(prev_df, curr_df, row_change_alert_pct=20.0, null_change_alert_pct=10.0)
    assert any("Row count" in a["title"] for a in alerts)


def test_onboarding_progress():
    status = summarize_onboarding_status({"raw_data": object(), "cleaned_data": None})
    assert status["completed"] == 1
    assert status["progress_pct"] > 0

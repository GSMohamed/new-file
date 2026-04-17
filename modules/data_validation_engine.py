"""
Data Validation Engine
Automated rule generation, validation, and pass/fail reporting.
Inspired by Great Expectations / Pandera.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import re
import streamlit as st


@dataclass
class ValidationRule:
    """A single validation rule."""
    column: str
    rule_type: str  # not_null, unique, range, regex, dtype, custom
    description: str
    params: Dict[str, Any] = field(default_factory=dict)
    severity: str = "error"  # error, warning, info

    def to_dict(self) -> Dict:
        return {
            "column": self.column,
            "rule_type": self.rule_type,
            "description": self.description,
            "params": self.params,
            "severity": self.severity,
        }


@dataclass
class ValidationResult:
    """Result of a single rule check."""
    rule: ValidationRule
    passed: bool
    failing_count: int
    failing_pct: float
    message: str
    failing_indices: Optional[List[int]] = None


@dataclass
class ValidationReport:
    """Full validation report."""
    total_rules: int
    passed: int
    failed: int
    warnings: int
    results: List[ValidationResult]
    overall_pass: bool
    pass_rate: float


class DataValidationEngine:
    """Automated data validation engine."""

    def auto_generate_rules(self, df: pd.DataFrame) -> List[ValidationRule]:
        """Auto-generate validation rules based on data profile."""
        rules = []

        for col in df.columns:
            s = df[col]
            missing_pct = s.isna().mean() * 100

            # Not-null rule if column has < 5% missing
            if missing_pct < 5:
                rules.append(ValidationRule(
                    column=col,
                    rule_type="not_null",
                    description=f"'{col}' should not contain null values",
                    severity="error" if missing_pct == 0 else "warning",
                ))

            if pd.api.types.is_numeric_dtype(s):
                s_clean = s.dropna()
                if len(s_clean) > 0:
                    q1 = float(s_clean.quantile(0.01))
                    q99 = float(s_clean.quantile(0.99))
                    # Range rule
                    rules.append(ValidationRule(
                        column=col,
                        rule_type="range",
                        description=f"'{col}' should be between {q1:.2f} and {q99:.2f}",
                        params={"min": q1, "max": q99},
                        severity="warning",
                    ))

                    # Non-negative rule if all values are >= 0
                    if s_clean.min() >= 0:
                        rules.append(ValidationRule(
                            column=col,
                            rule_type="range",
                            description=f"'{col}' should be non-negative",
                            params={"min": 0},
                            severity="error",
                        ))

            else:
                s_clean = s.dropna()
                if len(s_clean) > 0:
                    n_unique = s_clean.nunique()
                    # If low cardinality, create allowed values rule
                    if 2 <= n_unique <= 20:
                        allowed = s_clean.unique().tolist()
                        rules.append(ValidationRule(
                            column=col,
                            rule_type="allowed_values",
                            description=f"'{col}' should only contain known categories",
                            params={"values": [str(v) for v in allowed]},
                            severity="warning",
                        ))

                    # Uniqueness rule if > 95% unique
                    if n_unique / len(s_clean) > 0.95:
                        rules.append(ValidationRule(
                            column=col,
                            rule_type="unique",
                            description=f"'{col}' should contain unique values (potential ID)",
                            severity="info",
                        ))

                    # Max length rule
                    max_len = int(s_clean.astype(str).str.len().max())
                    if max_len > 0:
                        rules.append(ValidationRule(
                            column=col,
                            rule_type="max_length",
                            description=f"'{col}' max length should be <= {max_len + 10}",
                            params={"max_length": max_len + 10},
                            severity="info",
                        ))

        return rules

    def validate(self, df: pd.DataFrame, rules: List[ValidationRule]) -> ValidationReport:
        """Validate a DataFrame against a list of rules."""
        results = []
        for rule in rules:
            result = self._check_rule(df, rule)
            results.append(result)

        passed = sum(1 for r in results if r.passed)
        errors = sum(1 for r in results if not r.passed and r.rule.severity == "error")
        warns = sum(1 for r in results if not r.passed and r.rule.severity == "warning")

        return ValidationReport(
            total_rules=len(rules),
            passed=passed,
            failed=len(results) - passed,
            warnings=warns,
            results=results,
            overall_pass=errors == 0,
            pass_rate=passed / len(rules) * 100 if rules else 0,
        )

    def _check_rule(self, df: pd.DataFrame, rule: ValidationRule) -> ValidationResult:
        """Check a single validation rule."""
        col = rule.column
        if col not in df.columns:
            return ValidationResult(
                rule=rule, passed=False, failing_count=0, failing_pct=0,
                message=f"Column '{col}' not found in DataFrame",
            )

        s = df[col]
        n = len(s)

        if rule.rule_type == "not_null":
            failing = s.isna()
            fail_count = int(failing.sum())
            return ValidationResult(
                rule=rule,
                passed=fail_count == 0,
                failing_count=fail_count,
                failing_pct=fail_count / n * 100,
                message=f"{fail_count} null values found" if fail_count > 0 else "OK",
            )

        elif rule.rule_type == "unique":
            dup = s.dropna().duplicated()
            fail_count = int(dup.sum())
            return ValidationResult(
                rule=rule,
                passed=fail_count == 0,
                failing_count=fail_count,
                failing_pct=fail_count / n * 100,
                message=f"{fail_count} duplicates found" if fail_count > 0 else "OK",
            )

        elif rule.rule_type == "range":
            s_num = pd.to_numeric(s, errors="coerce")
            failing = pd.Series(False, index=s.index)
            min_val = rule.params.get("min")
            max_val = rule.params.get("max")
            if min_val is not None:
                failing = failing | (s_num < min_val)
            if max_val is not None:
                failing = failing | (s_num > max_val)
            failing = failing & s_num.notna()
            fail_count = int(failing.sum())
            return ValidationResult(
                rule=rule,
                passed=fail_count == 0,
                failing_count=fail_count,
                failing_pct=fail_count / n * 100,
                message=f"{fail_count} values out of range" if fail_count > 0 else "OK",
            )

        elif rule.rule_type == "allowed_values":
            allowed = rule.params.get("values", [])
            s_str = s.dropna().astype(str)
            failing_mask = ~s_str.isin(allowed)
            fail_count = int(failing_mask.sum())
            return ValidationResult(
                rule=rule,
                passed=fail_count == 0,
                failing_count=fail_count,
                failing_pct=fail_count / n * 100,
                message=f"{fail_count} unexpected values" if fail_count > 0 else "OK",
            )

        elif rule.rule_type == "max_length":
            max_len = rule.params.get("max_length", 255)
            lengths = s.dropna().astype(str).str.len()
            failing = lengths > max_len
            fail_count = int(failing.sum())
            return ValidationResult(
                rule=rule,
                passed=fail_count == 0,
                failing_count=fail_count,
                failing_pct=fail_count / n * 100,
                message=f"{fail_count} values exceed max length" if fail_count > 0 else "OK",
            )

        elif rule.rule_type == "regex":
            pattern = rule.params.get("pattern", "")
            if not pattern:
                return ValidationResult(rule=rule, passed=True, failing_count=0,
                                        failing_pct=0, message="No pattern")
            s_str = s.dropna().astype(str)
            matches = s_str.str.match(pattern, na=False)
            fail_count = int((~matches).sum())
            return ValidationResult(
                rule=rule,
                passed=fail_count == 0,
                failing_count=fail_count,
                failing_pct=fail_count / n * 100,
                message=f"{fail_count} values don't match pattern" if fail_count > 0 else "OK",
            )

        return ValidationResult(rule=rule, passed=True, failing_count=0,
                                failing_pct=0, message="Unknown rule type")


def render_data_validation_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Data Validation Streamlit UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(59,130,246,0.12),rgba(139,92,246,0.08));
                border:1px solid rgba(59,130,246,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#3b82f6;">✅ Data Validation Engine</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Auto-generate validation rules, run checks, and produce pass/fail reports.
        </p>
    </div>
    """, unsafe_allow_html=True)

    engine = DataValidationEngine()

    # Auto-generate rules
    if "dv_rules" not in st.session_state:
        with st.spinner("Analyzing data and generating rules..."):
            st.session_state["dv_rules"] = engine.auto_generate_rules(df)

    rules = st.session_state["dv_rules"]

    val_tabs = st.tabs(["📜 Rules", "🔍 Validation Results", "➕ Custom Rules"])

    with val_tabs[0]:
        _render_rules_list(rules)

    with val_tabs[1]:
        _render_validation_results(engine, df, rules)

    with val_tabs[2]:
        _render_custom_rules(df, rules)


def _render_rules_list(rules: List[ValidationRule]):
    """Render the list of validation rules."""
    st.subheader(f"Validation Rules ({len(rules)})")

    by_severity = {"error": [], "warning": [], "info": []}
    for r in rules:
        by_severity.get(r.severity, []).append(r)

    for sev, icon, color in [("error", "🔴", "#ef4444"), ("warning", "🟡", "#f59e0b"), ("info", "🔵", "#3b82f6")]:
        items = by_severity[sev]
        if items:
            st.markdown(f"**{icon} {sev.title()} Rules ({len(items)})**")
            data = [{"Column": r.column, "Type": r.rule_type, "Description": r.description} for r in items]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def _render_validation_results(engine: DataValidationEngine, df: pd.DataFrame,
                                rules: List[ValidationRule]):
    """Run validation and render results."""
    if st.button("🔍 Run Validation", key="dv_run_btn", use_container_width=True):
        with st.spinner("Validating..."):
            report = engine.validate(df, rules)
            st.session_state["dv_report"] = report

    report = st.session_state.get("dv_report")
    if report is None:
        st.info("Click 'Run Validation' to validate your data.")
        return

    # Summary metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Rules", report.total_rules)
    c2.metric("Passed", report.passed)
    c3.metric("Failed", report.failed)
    c4.metric("Pass Rate", f"{report.pass_rate:.0f}%")

    if report.overall_pass:
        st.success("🎉 All error-level checks passed!")
    else:
        st.error("❌ Some error-level checks failed.")

    # Results chart
    st.subheader("Results Breakdown")
    fig = go.Figure(data=[
        go.Bar(name="Passed", x=["Validation"], y=[report.passed], marker_color="#10b981"),
        go.Bar(name="Failed", x=["Validation"], y=[report.failed], marker_color="#ef4444"),
    ])
    fig.update_layout(barmode="stack", template="plotly_dark", height=250,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # Detailed results
    st.subheader("Detailed Results")
    for r in report.results:
        icon = "✅" if r.passed else ("🔴" if r.rule.severity == "error" else "🟡")
        with st.expander(f"{icon} {r.rule.description}"):
            if r.passed:
                st.success(r.message)
            else:
                st.error(f"{r.message} ({r.failing_pct:.1f}% failing)")
            st.caption(f"Column: {r.rule.column} | Type: {r.rule.rule_type} | Severity: {r.rule.severity}")


def _render_custom_rules(df: pd.DataFrame, rules: List[ValidationRule]):
    """Render custom rule builder."""
    st.subheader("Add Custom Rule")

    col_sel = st.selectbox("Column", df.columns.tolist(), key="dv_custom_col")
    rule_type = st.selectbox("Rule Type", ["not_null", "unique", "range", "regex", "allowed_values"],
                             key="dv_custom_type")

    params = {}
    if rule_type == "range":
        c1, c2 = st.columns(2)
        min_val = c1.number_input("Min Value", value=0.0, key="dv_custom_min")
        max_val = c2.number_input("Max Value", value=100.0, key="dv_custom_max")
        params = {"min": min_val, "max": max_val}
    elif rule_type == "regex":
        params["pattern"] = st.text_input("Regex Pattern", key="dv_custom_regex")
    elif rule_type == "allowed_values":
        vals = st.text_input("Allowed Values (comma-separated)", key="dv_custom_vals")
        params["values"] = [v.strip() for v in vals.split(",") if v.strip()]

    severity = st.select_slider("Severity", ["info", "warning", "error"], value="warning",
                                key="dv_custom_severity")

    if st.button("➕ Add Rule", key="dv_add_rule_btn"):
        new_rule = ValidationRule(
            column=col_sel,
            rule_type=rule_type,
            description=f"Custom: {rule_type} on '{col_sel}'",
            params=params,
            severity=severity,
        )
        rules.append(new_rule)
        st.session_state["dv_rules"] = rules
        st.success(f"Rule added! Total: {len(rules)}")
        st.rerun()

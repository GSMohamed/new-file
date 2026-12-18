"""Data governance: PII detection + role-scoped data access policy."""
import re

import pandas as pd

from app.core.rbac import ROLE_ACCESS_POLICIES

_PII_PATTERNS = {
    "email": re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+"),
    "phone": re.compile(r"\+?\d[\d\s\-]{7,}\d"),
}
_PII_NAMES = ["email", "phone", "ssn", "national", "passport", "iban", "card", "هاتف", "بريد"]


def detect_pii(df: pd.DataFrame) -> list[dict]:
    findings = []
    for col in df.columns:
        low = col.lower()
        by_name = any(k in low for k in _PII_NAMES)
        by_value = False
        s = df[col].dropna().astype(str).head(200)
        for kind, rx in _PII_PATTERNS.items():
            if len(s) and s.str.contains(rx, regex=True).mean() > 0.3:
                by_value = True
                findings.append({"column": col, "pii_type": kind, "detected_by": "value"})
                break
        if by_name and not by_value:
            findings.append({"column": col, "pii_type": "name-based", "detected_by": "name"})
    return findings


def access_policy(role: str) -> dict:
    return ROLE_ACCESS_POLICIES.get(role, ROLE_ACCESS_POLICIES["employee"])
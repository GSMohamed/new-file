"""Row-Level Security: filter a DataFrame to the rows a user's role may see.

Mirrors ROLE_ACCESS_POLICIES.data_scope from rbac.py:
  organization -> all rows
  department   -> rows matching the user's department column
  team         -> rows matching the user's team column
  sandbox      -> capped sample
"""
import pandas as pd

from app.core.rbac import ROLE_ACCESS_POLICIES


def apply_rls(df: pd.DataFrame, role: str, department: str | None = None,
              team: str | None = None) -> pd.DataFrame:
    policy = ROLE_ACCESS_POLICIES.get(role, ROLE_ACCESS_POLICIES["employee"])
    scope = policy["data_scope"]
    if scope == "organization":
        return df
    if scope == "department" and department:
        col = next((c for c in df.columns if "department" in c.lower() or "قسم" in c), None)
        if col:
            return df[df[col].astype(str) == str(department)]
    if scope == "team" and team:
        col = next((c for c in df.columns if "team" in c.lower() or "فريق" in c), None)
        if col:
            return df[df[col].astype(str) == str(team)]
    if scope == "sandbox":
        return df.head(policy.get("max_export_rows", 250_000))
    return df


def enforce_export_limit(df: pd.DataFrame, role: str) -> pd.DataFrame:
    cap = ROLE_ACCESS_POLICIES.get(role, {}).get("max_export_rows", 200_000)
    return df.head(cap)
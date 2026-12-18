"""Data profiler + heuristic AutoMapper (framework-free port of profiler.py)."""
import re

import pandas as pd


class DataProfiler:
    def schema_report(self, df: pd.DataFrame) -> list[dict]:
        if df is None or df.empty:
            return []
        return [
            {
                "column": col,
                "type": str(df[col].dtype),
                "nulls": int(df[col].isnull().sum()),
                "unique": int(df[col].nunique()),
                "example": (df[col].dropna().iloc[0] if not df[col].dropna().empty else None),
            }
            for col in df.columns
        ]

    def ai_context(self, df: pd.DataFrame) -> str:
        if df is None:
            return "No data available."
        lines = [f"Rows: {len(df)}"]
        for col in df.columns:
            sample = df[col].dropna().head(3).tolist()
            lines.append(f"- {col} ({df[col].dtype}): e.g., {sample}")
        return "\n".join(lines)


class AutoMapper:
    """Deterministic concept-to-column mapping (no AI)."""
    CONCEPTS = {
        "revenue": {"synonyms": ["sales", "revenue", "amount", "total_price", "gross_sales",
                                 "turnover", "transaction_value", "price", "salary", "income", "pay"],
                    "regex": r"(sales?|rev(enue)?|amt|amount|price|total|salary|income|pay)"},
        "quantity": {"synonyms": ["quantity", "qty", "units", "volume", "count", "pieces", "items"],
                     "regex": r"(q(uan)?t(it)?y|units?|vol(ume)?|count)"},
        "profit": {"synonyms": ["profit", "margin", "net_income", "earnings", "net_profit"],
                   "regex": r"(profit|margin|earn(ings)?|net)"},
        "date": {"synonyms": ["date", "order_date", "timestamp", "time", "day", "created_at"],
                 "regex": r"(date|time|stamp|day)"},
        "customer": {"synonyms": ["customer", "cust_id", "client", "user", "user_id", "email"],
                     "regex": r"(cust(omer)?|client|user)"},
    }

    def find_column(self, df: pd.DataFrame, concept: str) -> str | None:
        if df is None or concept.lower() not in self.CONCEPTS:
            return None
        cfg = self.CONCEPTS[concept.lower()]
        cols_lower = [c.lower() for c in df.columns]
        for syn in cfg["synonyms"]:
            if syn in cols_lower:
                return df.columns[cols_lower.index(syn)]
        for col in df.columns:
            low = col.lower()
            if any(syn in low for syn in cfg["synonyms"]):
                return col
            if re.search(cfg["regex"], low):
                return col
        return None
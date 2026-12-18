"""Natural-language-to-SQL over an in-memory DuckDB (port of nl2sql_engine.py).

Heuristic translator works with zero AI key. If an AI key is configured, the
router can pass richer prompts, but the default path is fully offline.
SECURITY: only SELECT/WITH queries are executed.
"""
import re

import numpy as np
import pandas as pd


class NL2SQLEngine:
    def __init__(self, table: str = "data"):
        self.table = table
        self.df: pd.DataFrame | None = None
        try:
            import duckdb
            self.db = duckdb.connect(":memory:")
        except ImportError:
            self.db = None

    def load(self, df: pd.DataFrame):
        self.df = df.copy()
        if self.db is not None:
            self.db.register(self.table, self.df)

    # ---- heuristic NL -> SQL (Arabic + English) ----
    def translate(self, q: str) -> str:
        ql = q.lower().strip()
        cols = list(self.df.columns) if self.df is not None else []
        num = [c for c in cols if pd.api.types.is_numeric_dtype(self.df[c])]
        cat = [c for c in cols if self.df[c].dtype == "object"]
        date = [c for c in cols if np.issubdtype(self.df[c].dtype, np.datetime64)]
        t = self.table

        def find(colset):
            for c in colset:
                if c.lower() in ql:
                    return c
                for p in c.lower().replace("_", " ").split():
                    if len(p) >= 3 and p in ql:
                        return c
            return None

        if any(w in ql for w in ["عدد الصفوف", "كم صف", "how many rows", "row count", "count all"]):
            return f'SELECT COUNT(*) AS total_count FROM {t}'
        top = re.search(r'(?:أعلى|اعلى|top|أكبر|أكثر|highest)\s*(\d+)?', ql)
        if top:
            n = int(top.group(1)) if top.group(1) else 10
            tgt = find(num) or (num[0] if num else None)
            grp = find(cat) or (cat[0] if cat else None)
            if tgt and grp:
                return f'SELECT "{grp}", ROUND(SUM("{tgt}"),2) AS total FROM {t} GROUP BY "{grp}" ORDER BY total DESC LIMIT {n}'
            if tgt:
                return f'SELECT * FROM {t} ORDER BY "{tgt}" DESC LIMIT {n}'
        if any(w in ql for w in ["مجموع", "إجمالي", "total", "sum"]):
            tgt = find(num) or (num[0] if num else None); grp = find(cat)
            if tgt and grp:
                return f'SELECT "{grp}", ROUND(SUM("{tgt}"),2) AS total FROM {t} GROUP BY "{grp}" ORDER BY total DESC'
            if tgt:
                return f'SELECT ROUND(SUM("{tgt}"),2) AS total FROM {t}'
        if any(w in ql for w in ["متوسط", "معدل", "average", "avg", "mean"]):
            tgt = find(num) or (num[0] if num else None); grp = find(cat)
            if tgt and grp:
                return f'SELECT "{grp}", ROUND(AVG("{tgt}"),2) AS average FROM {t} GROUP BY "{grp}" ORDER BY average DESC'
            if tgt:
                return f'SELECT ROUND(AVG("{tgt}"),2) AS average FROM {t}'
        if any(w in ql for w in ["توزيع", "نسبة", "distribution", "percentage", "breakdown"]):
            tgt = find(cat) or (cat[0] if cat else None)
            if tgt:
                return (f'SELECT "{tgt}", COUNT(*) AS count, '
                        f'ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM {t}),1) AS percentage '
                        f'FROM {t} GROUP BY "{tgt}" ORDER BY count DESC')
        if any(w in ql for w in ["شاذ", "outlier", "anomal"]):
            tgt = find(num) or (num[0] if num else None)
            if tgt:
                return (f'SELECT * FROM {t} WHERE "{tgt}" > (SELECT AVG("{tgt}")+2*STDDEV("{tgt}") FROM {t}) '
                        f'OR "{tgt}" < (SELECT AVG("{tgt}")-2*STDDEV("{tgt}") FROM {t}) LIMIT 50')
        if any(w in ql for w in ["علاقة", "ارتباط", "correlation", "corr"]) and len(num) >= 2:
            c1 = find(num) or num[0]; c2 = next((c for c in num if c != c1), num[0])
            return f'SELECT ROUND(CORR("{c1}","{c2}"),4) AS correlation FROM {t}'
        if date and any(w in ql for w in ["اتجاه", "trend", "over time", "شهري", "monthly"]):
            nc = find(num) or (num[0] if num else None)
            if nc:
                return f'SELECT "{date[0]}", ROUND(SUM("{nc}"),2) AS total FROM {t} GROUP BY "{date[0]}" ORDER BY "{date[0]}"'
        return f'SELECT * FROM {t} LIMIT 20'

    def _is_safe(self, sql: str) -> bool:
        s = sql.strip().lower().rstrip(";")
        if ";" in s:
            return False
        return s.startswith(("select", "with"))

    def ask(self, question: str) -> dict:
        if self.df is None:
            return {"error": "No data loaded", "sql": None, "rows": []}
        if self.db is None:
            return {"error": "DuckDB not available (pip install duckdb).", "sql": None, "rows": []}
        sql = self.translate(question)
        if not self._is_safe(sql):
            return {"error": "Only read-only SELECT queries are allowed.", "sql": sql, "rows": []}
        try:
            result = self.db.execute(sql).fetchdf()
        except Exception as e:
            return {"error": str(e), "sql": sql, "rows": []}
        chart = self._suggest_chart(result)
        return {"error": None, "sql": sql,
                "columns": list(result.columns),
                "rows": result.head(100).fillna("").astype(str).to_dict(orient="records"),
                "chart": chart}

    def _suggest_chart(self, df: pd.DataFrame) -> dict | None:
        if df is None or df.empty or df.shape[1] < 2:
            return None
        cat = next((c for c in df.columns if df[c].dtype == "object"), None)
        num = next((c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])), None)
        if cat and num:
            return {"type": "bar", "x": cat, "y": num}
        return None
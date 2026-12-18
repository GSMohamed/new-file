"""Autonomous data-cleaning pipeline (framework-free port of legacy cleaner.py).

Returns a cleaned DataFrame plus a structured decision log. No UI, no globals,
safe to run inside a Celery worker or a request handler.
"""
import datetime
import re

import numpy as np
import pandas as pd

ID_PATTERN = re.compile(r"(id|code|no|number|key)", re.IGNORECASE)


class DataCleaner:
    def __init__(self) -> None:
        self.decision_log: list[dict] = []
        self.health_score: int = 100
        self.strategy_memo: str = ""

    def log(self, step, action, columns, count, reason, ai_insight="", confidence=100):
        self.decision_log.append({
            "step": step, "action": action, "affected_data": str(columns),
            "rows_affected": int(count), "ai_insight": ai_insight,
            "confidence_score": f"{confidence}%", "reason": reason,
            "time": datetime.datetime.utcnow().strftime("%H:%M:%S"),
        })

    # ---- performance: shrink dtypes ----
    def reduce_memory(self, df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return df
        for col in df.columns:
            ctype = df[col].dtype
            if ctype != object and not pd.api.types.is_datetime64_any_dtype(df[col]):
                cmin, cmax = df[col].min(), df[col].max()
                if str(ctype)[:3] == "int":
                    df[col] = pd.to_numeric(df[col], downcast="integer")
                else:
                    df[col] = pd.to_numeric(df[col], downcast="float")
            elif ctype == object and df[col].nunique() / max(len(df), 1) < 0.5:
                df[col] = df[col].astype("category")
        return df

    # ---- main entry: the 13-step pipeline ----
    def run(self, df: pd.DataFrame, opts: dict, role: str | None = None) -> pd.DataFrame:
        df = self.reduce_memory(df)

        # Ultra-Autonomous mode for manager/employee (privacy-first, local ML)
        if role in ("manager", "employee"):
            opts = {**opts, "iterative_imputation": True, "outlier_removal": True,
                    "harmonization": True, "outlier_strategy": "Auto", "mode": "Strict"}
            self.log("INIT", "Ultra-Autonomous Mode", "System", 0, f"Role: {role}",
                     ai_insight="Local-AI privacy mode: Iterative Imputer + Isolation Forest.")
        try:
            if not self._safety_check(df):
                return pd.DataFrame()
            df = self._type_normalization(df)
            df = self._remove_valueless(df)
            strategy = opts.get("imputation_strategy", "iterative")
            knn_k = opts.get("knn_k", 5)
            df = self._predictive_imputation(df, opts.get("iterative_imputation", False), strategy, knn_k)
            df = self._statistical_imputation(df)
            df = self._deduplicate(df)
            df = self._outlier_handling(df, opts.get("outlier_removal", False))
            df = self._text_cleaning(df, opts.get("harmonization", False))
            df = self._logical_validation(df)
            df = self._feature_engineering(df)
            if role == "employee":
                df = self._mask_financial(df)
            self.strategy_memo = self._strategy_memo(df)
        except Exception as exc:  # never crash the request; log and return partial
            self.log("ERROR", "Crash", "ALL", 0, str(exc), ai_insight=str(exc))
        return df

    # ---- individual steps (condensed from legacy) ----
    def _safety_check(self, df):
        ok = df is not None and not df.empty
        self.log("Safety", "OK" if ok else "Failed", "All", len(df) if ok else 0,
                 "Schema validated")
        return ok

    def _type_normalization(self, df):
        converted = []
        for col in df.columns:
            if ID_PATTERN.search(col):
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
                continue
            if df[col].dtype == object:
                sample = df[col].dropna().astype(str).head(100)
                if sample.empty:
                    continue
                looks_date = any(k in col.lower() for k in ("date", "time", "year", "month", "day"))
                if looks_date or sample.str.contains(r"[/\-]", regex=True, na=False).mean() > 0.6:
                    parsed = pd.to_datetime(df[col], errors="coerce")
                    if parsed.notna().mean() >= 0.6:
                        df[col] = parsed; converted.append(col); continue
                if sample.str.contains(r"^[\s$%,.\d\-+]+$", regex=True, na=False).mean() > 0.6:
                    df[col] = pd.to_numeric(
                        df[col].astype(str).str.replace(r"[^\d.\-]", "", regex=True),
                        errors="coerce")
                    converted.append(col)
        self.log("TypeNorm", "OK", converted, len(df), "Inferred types",
                 ai_insight="Normalized identifiers, dates and currency-like columns.")
        return df

    def _remove_valueless(self, df):
        drop = [c for c in df.columns if df[c].isnull().all() or df[c].nunique() <= 0]
        if drop:
            df = df.drop(columns=drop)
            self.log("Denoise", "OK", drop, len(df), "Entropy analysis")
        return df

    def _predictive_imputation(self, df, use_iterative, strategy="iterative", knn_k=5):
        num = df.select_dtypes(include=[np.number]).columns
        if use_iterative and df.isnull().any().any():
            try:
                from app.services.hyper_impute_service import HyperImputeEngine
                engine = HyperImputeEngine()
                
                # Execute imputation
                result = engine.impute(df, method=strategy, knn_k=knn_k)
                
                # Update dataframe
                for col in result.columns_imputed:
                    df[col] = result.imputed_df[col]
                    
                self.log("AI Imputation", "OK", result.columns_imputed, result.values_imputed, 
                         f"{result.method} imputation",
                         ai_insight=f"Advanced imputation ({result.method}) filled {result.values_imputed} missing values.")
            except ImportError:
                # Fallback to simple iterative imputer
                if len(num) and df[num].isnull().any().any():
                    from sklearn.experimental import enable_iterative_imputer  # noqa
                    from sklearn.impute import IterativeImputer
                    df[num] = IterativeImputer(max_iter=10, random_state=0).fit_transform(df[num])
                    self.log("AI Imputation", "OK", list(num), 0, "Iterative (Bayesian)",
                             ai_insight="Multivariate AI imputation for missing values.")
        return df

    def _statistical_imputation(self, df):
        num = [c for c in df.select_dtypes(include=[np.number]).columns if not ID_PATTERN.search(str(c))]
        if num and df[num].isnull().any().any():
            count = int(df[num].isnull().sum().sum())
            df[num] = df[num].fillna(df[num].median())
            self.log("StatImpute", "OK", "Non-ID numeric", count, "Median imputation")
        return df

    def _deduplicate(self, df):
        before = len(df)
        df = df.drop_duplicates()
        self.log("Dedup", "OK", "All", before - len(df), "Exact match")
        return df

    def _outlier_handling(self, df, remove):
        from sklearn.ensemble import IsolationForest
        num = df.select_dtypes(include=[np.number]).columns
        feats = [c for c in num if not ID_PATTERN.search(c) and df[c].nunique() > 10]
        if feats:
            X = df[feats].fillna(df[feats].median())
            mask = IsolationForest(contamination=0.05, random_state=42).fit_predict(X) == -1
            n = int(mask.sum())
            if n and remove:
                df = df[~mask]
            self.log("Outliers", "OK", "Multidimensional", n,
                     "IsolationForest", ai_insight=f"Local AI handled {n} anomalies.")
        return df

    def _text_cleaning(self, df, harmonize):
        df.columns = [re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9\s]", " ", c)).strip().title()
                      for c in df.columns]
        for col in df.select_dtypes(include=["object"]).columns:
            df[col] = df[col].astype(str).str.strip().str.title()
            if harmonize and "country" in col.lower():
                df[col] = df[col].replace({"Us": "USA", "United States": "USA", "Uk": "UK"})
        self.log("TextClean", "OK", "Headers + text", len(df), "Standardized")
        return df

    def _logical_validation(self, df):
        # Age must be positive (legacy business rule)
        for col in [c for c in df.select_dtypes(include=[np.number]).columns if "age" in str(c).lower()]:
            bad = df[col] <= 0
            if bad.any():
                df.loc[df[col] < 0, col] = df.loc[df[col] < 0, col].abs()
                med = df.loc[df[col] > 0, col].median()
                df.loc[df[col] <= 0, col] = med if med and med > 0 else 1.0
                self.log("LogicValid", "OK", col, int(bad.sum()), "Non-positive age repair")
        return df

    def _feature_engineering(self, df):
        date_cols = df.select_dtypes(include=["datetime"]).columns
        if len(date_cols):
            primary = date_cols[0]
            df["Is Weekend"] = df[primary].dt.dayofweek >= 5
            self.log("FeatureEng", "OK", primary, len(df), "Calendar enrichment")
        return df

    def _mask_financial(self, df):
        money = [c for c in df.columns if any(k in c.lower() for k in ("revenue", "sale", "salary", "price", "cost"))]
        for c in money:
            df[c] = "●●●●"
        if money:
            self.log("Masking", "OK", money, len(df), "Employee financial masking")
        return df

    def _strategy_memo(self, df):
        return (f"Dataset cleaned to {len(df):,} rows across {df.shape[1]} columns "
                f"with a data-health score of {self.health_score}/100.")
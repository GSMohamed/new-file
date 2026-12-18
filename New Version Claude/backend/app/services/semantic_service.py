"""Semantic layer with a learning engine (port of semantic.py)."""
import json
import os
import threading

import pandas as pd
from rapidfuzz import fuzz, process

from app.services.profiler_service import AutoMapper

KB_PATH = os.environ.get("DDE_KB_PATH", "data/knowledge_base.json")
_ID_PATTERNS = ["id", "code", "key", "ref", "no", "num", "uuid", "serial", "index", "pk", "fk"]
_DATE_PATTERNS = ["date", "time", "year", "month", "day", "quarter", "week"]
_SYNONYMS = {
    "Revenue": ["revenue", "sales", "amount", "total", "income", "gmv", "turnover"],
    "Cost": ["cost", "spend", "expense", "cogs"],
    "Profit": ["profit", "margin", "earnings"],
    "Quantity": ["qty", "quantity", "units", "volume", "count", "items"],
}


def _empty_kb():
    return {"confirmed_rules": {"metrics": {}, "concepts": {}}, "user_suggestions": {},
            "conflicts": {}, "file_fingerprints": {}, "synonym_map": {}, "auto_trained_files": []}


class SemanticLayer:
    def __init__(self):
        self.mapper = AutoMapper()
        self._lock = threading.RLock()
        self.kb = self._load()

    def _load(self):
        if os.path.exists(KB_PATH):
            try:
                with open(KB_PATH, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return _empty_kb()
        return _empty_kb()

    def _save(self):
        with self._lock:
            os.makedirs(os.path.dirname(KB_PATH) or ".", exist_ok=True)
            with open(KB_PATH, "w", encoding="utf-8") as f:
                json.dump(self.kb, f, indent=2, ensure_ascii=False)

    def _fuzzy(self, name, target: dict, threshold=85):
        if not target:
            return None, 0
        if name in target:
            return name, 100
        match = process.extractOne(name, list(target.keys()), scorer=fuzz.token_sort_ratio)
        if match and match[1] >= threshold:
            return match[0], match[1]
        return None, (match[1] if match else 0)

    # ---- detection ----
    def detect_metrics(self, df: pd.DataFrame) -> list[dict]:
        if df is None:
            return []
        confirmed = self.kb["confirmed_rules"]["metrics"]
        out = []
        for col in df.columns:
            low = col.lower()
            concept = next((c for c, kws in _SYNONYMS.items() if any(k in low for k in kws)), None)
            is_id = any(p == low or f"_{p}" in low or f"{p}_" in low for p in _ID_PATTERNS)
            is_date = any(p in low for p in _DATE_PATTERNS) or pd.api.types.is_datetime64_any_dtype(df[col])
            is_num = pd.api.types.is_numeric_dtype(df[col])

            matched, score = self._fuzzy(col, confirmed)
            if matched:
                out.append({"name": col, "type": confirmed[matched], "source": "Golden Rule",
                            "status": "confirmed", "match_score": score})
                continue
            if is_id or (is_date and not concept) or not is_num:
                continue
            if concept:
                out.append({"name": col, "type": "Target Metric" if concept == "Revenue" else "Metric",
                            "source": f"Synonym ({concept})", "status": "ai_suggested"})
            elif df[col].nunique() > 5:
                out.append({"name": col, "type": "Potential Metric", "source": "Heuristic",
                            "status": "ai_suggested"})
        return out

    def detect_calculated(self, df: pd.DataFrame) -> list[dict]:
        if df is None or df.empty:
            return []
        def find(patterns):
            return next((c for c in df.columns if any(p in c.lower() for p in patterns)), None)
        price = find(["unit_price", "unitprice", "price_per"])
        qty = find(["qty", "quantity", "units", "count"])
        disc = find(["discount", "reduction"])
        tax = find(["tax", "vat"])
        total = find(["total", "sales", "revenue", "amount"])
        if price and qty and not total:
            calc = pd.to_numeric(df[price], errors="coerce").fillna(0) * pd.to_numeric(df[qty], errors="coerce").fillna(0)
            formula = f"{price} × {qty}"
            if disc:
                calc -= pd.to_numeric(df[disc], errors="coerce").fillna(0); formula += f" - {disc}"
            if tax:
                calc += pd.to_numeric(df[tax], errors="coerce").fillna(0); formula += f" + {tax}"
            return [{"name": "Calculated Total Sales", "type": "Calculated Metric",
                     "formula": f"Sum({formula})", "value": float(calc.sum()), "source": "Auto-Calculated"}]
        return []

    def analyze(self, df: pd.DataFrame) -> dict:
        metrics = self.detect_metrics(df)
        concepts = []
        confirmed_c = self.kb["confirmed_rules"]["concepts"]
        metric_names = {m["name"] for m in metrics}
        for col in (df.columns if df is not None else []):
            if col in metric_names:
                continue
            matched, score = self._fuzzy(col, confirmed_c)
            if matched:
                concepts.append({"name": col, "concept": confirmed_c[matched], "status": "confirmed", "score": score})
            else:
                low = col.lower()
                if pd.api.types.is_datetime64_any_dtype(df[col]) or any(x in low for x in _DATE_PATTERNS):
                    t = "Time Dimension"
                elif any(x in low for x in ["id", "code", "key", "no"]):
                    t = "Identifier"
                elif any(x in low for x in ["cat", "type", "group", "class"]):
                    t = "Category"
                else:
                    t = "Unclassified"
                concepts.append({"name": col, "concept": t, "status": "ai_suggested"})
                
        # Detect Domain
        from app.services.domain_detector_service import detect_domain
        from app.core.ai_config import chatbot
        domain_info = detect_domain(df, ai_config=chatbot)
                
        return {"detected_metrics": metrics, "calculated_metrics": self.detect_calculated(df),
                "concepts": concepts, "row_count": (0 if df is None else len(df)),
                "domain": domain_info}

    # ---- learning (voting) ----
    def learn(self, col: str, classification: str, persona: str = "User", is_metric: bool = True):
        target = "metrics" if is_metric else "concepts"
        if persona == "Admin":
            self.kb["confirmed_rules"]["metrics"].pop(col, None)
            self.kb["confirmed_rules"]["concepts"].pop(col, None)
            self.kb["confirmed_rules"][target][col] = classification
            self.kb["user_suggestions"].pop(col, None)
            self._save()
            return "confirmed"
        sug = self.kb["user_suggestions"].get(col)
        if not sug:
            self.kb["user_suggestions"][col] = {"type": classification, "is_metric": is_metric,
                                                "usage_count": 1, "voters": [persona], "status": "pending"}
        elif sug["type"] == classification:
            sug["usage_count"] += 1
            if persona not in sug["voters"]:
                sug["voters"].append(persona)
        else:
            self.kb["conflicts"][col] = {"existing": sug["type"], "proposed": classification, "status": "conflict"}
            self._save()
            return "conflict"
        self._save()
        return "learned"
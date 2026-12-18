"""Business logic auditor: scans data against logical rules."""
import numpy as np
import pandas as pd


def audit(df: pd.DataFrame) -> dict:
    findings, checked, passed = [], 0, 0

    def col_like(keys):
        return next((c for c in df.columns if any(k in c.lower() for k in keys)), None)

    date_cols = df.select_dtypes(include=["datetime"]).columns
    start = next((c for c in date_cols if any(k in c.lower() for k in ("order", "start"))), None)
    end = next((c for c in date_cols if any(k in c.lower() for k in ("delivery", "ship", "end"))), None)

    # Rule 1: delivery >= order
    if start and end and start != end:
        checked += 1
        bad = int((df[end] < df[start]).sum())
        if bad:
            findings.append({"rule": "delivery_date >= order_date", "severity": "critical",
                             "title": "Delivery date before order date", "rows": bad})
        else:
            passed += 1

    # Rule 2: discount <= 1.0
    disc = col_like(["discount"])
    if disc:
        checked += 1
        s = pd.to_numeric(df[disc], errors="coerce")
        bad = int((s > 1.0).sum())
        if bad:
            findings.append({"rule": "discount <= 1.0", "severity": "critical",
                             "title": "Discount exceeds 100%", "rows": bad})
        else:
            passed += 1

    # Rule 3: age > 0
    age = col_like(["age"])
    if age:
        checked += 1
        s = pd.to_numeric(df[age], errors="coerce")
        bad = int((s <= 0).sum())
        if bad:
            findings.append({"rule": "age > 0", "severity": "warning",
                             "title": "Non-positive age", "rows": bad})
        else:
            passed += 1

    # Rule 4: revenue >= cost
    rev, cost = col_like(["revenue", "sales"]), col_like(["cost", "cogs"])
    if rev and cost:
        checked += 1
        bad = int((pd.to_numeric(df[rev], errors="coerce") < pd.to_numeric(df[cost], errors="coerce")).sum())
        if bad:
            findings.append({"rule": "revenue >= cost", "severity": "warning",
                             "title": "Revenue below cost", "rows": bad})
        else:
            passed += 1

    critical = sum(1 for f in findings if f["severity"] == "critical")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    
    # Run correlation engine
    from app.services.correlation_service import CorrelationEngine
    corr_engine = CorrelationEngine()
    correlations = corr_engine.get_correlation_summary(df, top_n=5)
    
    # Run rule architect
    from app.services.rule_architect_service import RuleBasedArchitect
    architect = RuleBasedArchitect()
    blueprint = architect.generate_strategy(df)
    
    return {"checked": checked, "critical": critical, "warnings": warnings,
            "passed": passed, "findings": findings, 
            "correlations": correlations["top_relationships"],
            "blueprint": blueprint}
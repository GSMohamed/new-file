"""
Domain Detection: infer data domain (sales, finance, hr, etc.) from schema and sample.
Used to tailor dashboard and insight recommendations.
"""
import pandas as pd
from typing import Dict, Any, Optional


# Keyword hints per domain (column names)
DOMAIN_KEYWORDS = {
    "sales": ["sales", "revenue", "quantity", "product", "customer", "order", "invoice", "region", "branch", "revenue", "transaction"],
    "finance": ["profit", "cost", "margin", "balance", "asset", "liability", "cash", "expense", "income", "budget", "account"],
    "hr": ["employee", "salary", "department", "hire", "attrition", "performance", "leave", "role", "manager"],
    "operations": ["inventory", "warehouse", "ship", "logistics", "supply", "stock", "delivery", "order"],
    "marketing": ["campaign", "conversion", "lead", "channel", "segment", "cpc", "impression"],
}


def detect_domain(df: pd.DataFrame, ai_config: Optional[Any] = None) -> Dict[str, Any]:
    """
    Detect data domain from columns and a small sample.
    Returns: { "domain", "subdomain", "confidence", "hint" }
    """
    if df is None or df.empty:
        return {"domain": "other", "subdomain": "", "confidence": 0, "hint": "No data"}
    cols = [str(c).lower() for c in df.columns]
    sample_str = df.head(3).to_string(max_colwidth=15) if len(df) > 0 else ""

    # 1) Heuristic score from column names
    scores = {}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = sum(1 for k in keywords if any(k in c for c in cols))
        if score > 0:
            scores[domain] = score
    best_domain = max(scores, key=scores.get) if scores else "other"
    heuristic_confidence = min(80, 20 + 15 * scores.get(best_domain, 0))

    # 2) Optional: LLM refinement
    if ai_config and getattr(ai_config, "client", None):
        try:
            prompt = f"""Based on these column names and a tiny data sample, identify the business domain.
Columns: {list(df.columns)[:25]}
Sample (first 3 rows):
{sample_str[:800]}

Reply with ONLY a JSON object (no markdown):
{{"domain": "sales|finance|hr|operations|marketing|other", "subdomain": "short label e.g. retail sales", "confidence": 0-100}}"""
            resp = ai_config.chat(prompt, system_role="You output only valid JSON.")
            if isinstance(resp, str):
                resp = resp.strip().replace("```json", "").replace("```", "").strip()
                import json
                out = json.loads(resp)
                domain = out.get("domain", best_domain)
                if domain not in DOMAIN_KEYWORDS and domain != "other":
                    domain = best_domain
                return {
                    "domain": domain,
                    "subdomain": out.get("subdomain", ""),
                    "confidence": min(95, out.get("confidence", heuristic_confidence)),
                    "hint": f"AI: {domain} — {out.get('subdomain', '')}",
                }
        except Exception:
            pass

    return {
        "domain": best_domain,
        "subdomain": "",
        "confidence": heuristic_confidence,
        "hint": f"Heuristic: {best_domain}",
    }

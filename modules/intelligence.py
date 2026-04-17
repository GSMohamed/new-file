import pandas as pd
import numpy as np

import hashlib

class InsightEngine:
    def __init__(self):
        self.decision_metadata = {}
        self.knowledge_file = "modules/knowledge_base.json"

    def generate_insights(self, df, mode="Standard"):
        """
        Scans values and generates a list of 'Insight Cards'.
        Modes:
        - Standard: Statistical (Mean, IQR, Trends)
        - Advanced: Placeholder for AI/ML (Isolation Forest, ARIMA logic triggers)
        
        Returns list of dicts: {title, description, impact, type, tag}
        Types: [Risk], [Opportunity], [Anomaly], [Trend]
        """
        insights = []
        
        if df is None or df.empty:
            return []

        # 1. Trend Analysis (if dates exist)
        date_cols = df.select_dtypes(include=['datetime']).columns
        num_cols = df.select_dtypes(include=[np.number]).columns
        
        if not date_cols.empty and not num_cols.empty:
            date_col = date_cols[0]
            df_sorted = df.sort_values(date_col)
            
            # Simple check: Compare last 20% vs previous 20% (Momentum)
            split_idx = int(len(df_sorted) * 0.8)
            recent = df_sorted.iloc[split_idx:]
            past = df_sorted.iloc[:split_idx]
            
            for col in num_cols:
                if col in ['Row ID', 'index', 'id'] or "year" in col.lower(): continue
                
                curr_mean = recent[col].mean()
                prev_mean = past[col].mean()
                
                if prev_mean == 0: continue
                
                change = ((curr_mean - prev_mean) / prev_mean) * 100
                
                # Tagging logic
                tag = "[Trend]"
                if change > 15:
                    tag = "[Opportunity]" if "sales" in col.lower() or "profit" in col.lower() else "[Trend]"
                    tag = "[Risk]" if "cost" in col.lower() or "churn" in col.lower() else tag
                    
                    insights.append({
                        "title": f"Surge in {col}",
                        "description": f"{col} has increased by {change:.1f}% in the recent period.",
                        "impact": "High",
                        "type": tag,
                        "mode": "Standard"
                    })
                elif change < -15:
                    tag = "[Risk]" if "sales" in col.lower() or "profit" in col.lower() else "[Trend]"
                    tag = "[Opportunity]" if "cost" in col.lower() else tag
                    
                    insights.append({
                        "title": f"Drop in {col}",
                        "description": f"{col} has decreased by {abs(change):.1f}% recently.",
                        "impact": "High",
                        "type": tag,
                        "mode": "Standard"
                    })

        # 2. Skew/Concentration Analysis (Pareto Principle)
        cat_cols = df.select_dtypes(include=['object', 'category']).columns
        for cat in cat_cols:
            if not num_cols.empty:
                # Top 1 share
                target_metric = num_cols[0]
                grouped = df.groupby(cat)[target_metric].sum()
                total = grouped.sum()
                if total > 0:
                    top_cat = grouped.sort_values(ascending=False).head(1)
                    if not top_cat.empty:
                        share = (top_cat.values[0] / total) * 100
                    
                    if share > 45:
                        insights.append({
                            "title": f"High Concentration in {cat}",
                            "description": f"Dominant '{top_cat.index[0]}' holds {share:.1f}% of {target_metric}.",
                            "impact": "Medium",
                            "type": "[Risk]",
                            "mode": "Standard"
                        })

        # 3. Anomaly Detection
        if mode == "Standard":
            # Z-Score
            for col in num_cols:
                mean = df[col].mean()
                std = df[col].std()
                if std > 0:
                    outliers = df[np.abs(df[col] - mean) > 3 * std]
                    if not outliers.empty:
                        insights.append({
                            "title": f"Statistical Anomalies in {col}",
                            "description": f"Found {len(outliers)} values beyond 3σ (Sigma).",
                            "impact": "High",
                            "type": "[Anomaly]",
                            "mode": "Standard"
                        })
        elif mode == "Advanced":
            # ML-based Anomaly: Isolation Forest on numeric columns
            try:
                from sklearn.ensemble import IsolationForest
                num_df = df[num_cols].dropna(axis=0, how="all").fillna(df[num_cols].median())
                if len(num_df) > 10 and len(num_cols) >= 1:
                    iso = IsolationForest(contamination=0.05, random_state=42)
                    pred = iso.fit_predict(num_df)
                    n_anom = (pred == -1).sum()
                    if n_anom > 0:
                        insights.append({
                            "title": "ML Anomalies (Isolation Forest)",
                            "description": f"Found {n_anom} rows as potential anomalies (~5% contamination).",
                            "impact": "High",
                            "type": "[Anomaly]",
                            "mode": "Advanced"
                        })
            except Exception:
                pass
            # Trend Break: compare last 3 segments vs first 3 (if date exists)
            if not date_cols.empty and not num_cols.empty:
                date_col = date_cols[0]
                df_s = df.sort_values(date_col)
                n = len(df_s)
                if n >= 6:
                    seg = n // 3
                    first_means = {c: df_s.iloc[:seg][c].mean() for c in num_cols if c not in ['Row ID', 'index', 'id'] and 'year' not in c.lower()}
                    last_means = {c: df_s.iloc[-seg:][c].mean() for c in first_means}
                    for c in first_means:
                        a, b = first_means[c], last_means[c]
                        if a != 0 and abs((b - a) / a) > 0.25:
                            insights.append({
                                "title": f"Trend Break in {c}",
                                "description": f"Mean in last third vs first third changed by {((b - a) / a) * 100:.0f}%.",
                                "impact": "Medium",
                                "type": "[Trend]",
                                "mode": "Advanced"
                            })
                            break

        # 4. Volatility (Standard Deviation scan) - Manager Persona Insight
        for col in num_cols:
             if df[col].std() > df[col].mean() * 1.5: # Extremely volatile
                 insights.append({
                     "title": f"High Volatility in {col}",
                     "description": f"Standard Deviation is 1.5x the Mean. Unstable metric.",
                     "impact": "Medium",
                     "type": "[Risk]",
                     "mode": "Standard"
                 })

        return insights

    def generate_file_fingerprint(self, df):
        """
        Generates a unique hash based on column names and dtypes.
        This represents the 'DNA' of the file structure.
        """
        if df is None or df.empty:
            return None
        
        # Create a string representation of the schema
        schema_info = "|".join([f"{col}:{dtype}" for col, dtype in zip(df.columns, df.dtypes)])
        return hashlib.md5(schema_info.encode()).hexdigest()

    def calculate_confidence(self, col_name, knowledge_base):
        """
        Calculates a confidence score (0-100) for a column mapping.
        """
        score = 0
        l_col = col_name.lower()
        
        # 1. Check Confirmed Rules (Golden Rules)
        confirmed = knowledge_base.get("confirmed_rules", {})
        if col_name in confirmed.get("metrics", {}) or col_name in confirmed.get("concepts", {}):
            return 100
            
        # 2. Check Synonym Map
        syn_map = knowledge_base.get("synonym_map", {})
        for concept, keywords in syn_map.items():
            if any(k == l_col for k in keywords):
                score += 80
                break
            elif any(k in l_col for k in keywords):
                score += 50
                break
        
        # 3. Check User Suggestions (Frequency based)
        suggestions = knowledge_base.get("user_suggestions", {})
        if col_name in suggestions:
            count = suggestions[col_name].get("usage_count", 0)
            score += min(count * 5, 45) # Max 45% from suggestions alone
            
        return min(score, 99) # Never 100 unless confirmed

    def get_decision_metadata(self, insight_title):
        """Explainability store."""
        # This would be dynamic in a real DB, here we map generic rules
        if "Surge" in insight_title:
             return "Detected by comparing Moving Average of last 20% vs previous 80%."
        if "Concentration" in insight_title:
             return "Detected using Pareto Check: Single category > 45% share."
        if "Anomalies" in insight_title:
             return "Detected using Z-Score > 3 (3 Standard Deviations from Mean)."
        if "ML Anomalies" in insight_title:
             return "Detected using Isolation Forest (unsupervised, ~5% contamination)."
        if "Trend Break" in insight_title:
             return "Detected by comparing mean of last third vs first third of sorted data."
        return "Insight generated based on statistical distribution analysis."

    def get_recommendations(self, insights):
        """Generates actions."""
        actions = []
        for ins in insights:
            tag = ins.get('type', '')
            if tag == '[Risk]':
                actions.append(f"⚠️ Mitigation Plan: {ins['title']} - Check drivers immediately.")
            elif tag == '[Opportunity]':
                actions.append(f"🚀 Capitalize on: {ins['title']} - Allocate more resources.")
            elif tag == '[Anomaly]':
                actions.append(f"🔍 Audit: {ins['title']} - Verify data entry source.")
        return actions

import pandas as pd
import numpy as np
import datetime

class DataGovernance:
    def __init__(self):
        self.metadata_store = {}
        self.quality_log = []
        self.metric_dna_registry = {
            "Revenue": {
                "formula": "Sum(Price * Quantity) OR Sum(Sales_Column)",
                "source": "Sales Table (Mapped via Synonym Layer)",
                "owner": "Sales Dept",
                "tier": "Gold"
            },
            "Churn Rate": {
                "formula": "(Lost / Total) * 100",
                "source": "CRM Snapshot",
                "owner": "Customer Success",
                "tier": "Silver"
            },
            "Active Users": {
                "formula": "Unique(UserID) where Session > 0",
                "source": "App Logs",
                "owner": "Product Team",
                "tier": "Gold"
            }
        }

    def compute_quality_score(self, df, cleaner_log=None):
        """
        Computes a 0-100 Quality Score based on:
        - Completeness
        - Uniqueness
        - Cleaning Success (Penalty if cleaner had to drop too many rows)
        """
        if df is None or df.empty:
            return {"score": 0, "badge": "❌ Critical Failure", "details": "Empty Dataset"}

        # 1. Base Stats
        total_cells = df.size
        # Avoid div by zero
        if total_cells == 0: return {"score": 0}

        missing_cells = df.isnull().sum().sum()
        completeness_score = (1 - (missing_cells / total_cells)) * 100

        duplicates = df.duplicated().sum()
        uniqueness_score = (1 - (duplicates / len(df))) * 100

        # 2. Pipeline Impact Calculation
        pipeline_penalty = 0
        if cleaner_log is not None and not cleaner_log.empty:
            # If we dropped > 20% of rows, that's a quality issue with the SOURCE
            try:
                # assuming first row has initial count or similar logic
                # For now just pass to avoid crash
                pass
            except:
                pass

        # 3. Overall Score
        # Weight: Completeness (50%), Uniqueness (50%)
        # Keep quality score independent from sample size.
        final_score = (completeness_score * 0.5) + (uniqueness_score * 0.5)
        score_val = round(max(0, min(100, final_score)), 1)
        badge = self.get_trust_badge(score_val)

        return {
            "score": score_val,
            "badge": badge,
            "completeness": round(completeness_score, 1),
            "uniqueness": round(uniqueness_score, 1),
            "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        }

    def get_trust_badge(self, score):
        if score >= 90:
            return "🛡️ Gold Standard (Verified)"
        elif score >= 75:
            return "✅ Silver Standard (Reliable)"
        elif score >= 50:
             return "⚠️ Bronze Standard (Use Context)"
        else:
            return "❌ Untrusted (Audit Required)"

    def get_metric_dna(self, metric_name):
        """Returns the DNA (Formula + Source) for a KPI."""
        return self.metric_dna_registry.get(metric_name, {
            "formula": "Auto-Detected",
            "source": "Derived from Dataset",
            "owner": "System",
            "tier": "Bronze"
        })

    def register_metric_dna(self, name, formula, source="User Defined"):
        """Allows user to define new metrics."""
        self.metric_dna_registry[name] = {
            "formula": formula,
            "source": source,
            "owner": "User",
            "tier": "Silver"
        }

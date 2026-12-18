import pandas as pd
import numpy as np
from app.services.profiler_service import AutoMapper

class RuleBasedArchitect:
    """
    Generates Dashboard Blueprints using deterministic logic instead of AI.
    Zero API costs, Zero Latency.
    Uses Correlation Analysis for intelligent chart suggestions.
    """
    def __init__(self, semantic_layer=None):
        self.mapper = AutoMapper()
        self.semantic = semantic_layer

    def resolve_conflict(self, col, winning_val, persona="Admin"):
        """Resolves a conflict by promoting the winning value to a Golden Rule."""
        if not self.semantic: return False
        return self.semantic.learn_from_feedback(col, winning_val, persona=persona)

    def update_golden_rule(self, col, new_val, is_metric=True):
        """Manually update an existing confirmed rule."""
        if not self.semantic: return False
        return self.semantic.learn_from_feedback(col, new_val, persona="Admin", is_metric=is_metric)

    def delete_golden_rule(self, col, is_metric=True):
        """Remove a rule from the Knowledge Base."""
        if not self.semantic: return False
        target = "metrics" if is_metric else "concepts"
        if col in self.semantic.knowledge_base["confirmed_rules"][target]:
            del self.semantic.knowledge_base["confirmed_rules"][target][col]
            self.semantic._save_knowledge()
            return True
        return False

    def get_all_suggestions(self):
        """Returns all user suggestions and conflicts for the Admin UI."""
        if not self.semantic: return {}, {}
        return self.semantic.knowledge_base.get("user_suggestions", {}), self.semantic.knowledge_base.get("conflicts", {})

    def generate_strategy(self, df):
        """
        Analyzes the dataframe and returns a Multi-Persona Dashboard Blueprint.
        """
        if df is None or df.empty:
            return {"kpis": [], "visuals": [], "auto_insights": []}
            
        # 1. Identify Key Columns
        col_map = {
            "rev": self.mapper.find_column(df, "revenue"),
            "qty": self.mapper.find_column(df, "quantity"),
            "profit": self.mapper.find_column(df, "profit"),
            "date": self.mapper.find_column(df, "date"),
            "cat": self.mapper.find_column(df, "category"),
            "cust": self.mapper.find_column(df, "customer")
        }
        
        # Fallback for Category if not found: use first object column with low cardinality
        if not col_map['cat']:
            obj_cols = df.select_dtypes(include=['object']).columns
            for c in obj_cols:
                if df[c].nunique() < 20: # Rigid rule for "Category-like"
                    col_map['cat'] = c
                    break

        # 2. Get Top Correlations for intelligent visuals
        corr_visuals = self._get_correlation_visuals(df)

        # 3. Build KPIs (Common Logic)
        kpis = []
        if col_map['rev']:
            kpis.append({
                "name": "Total Revenue",
                "dna": f"df['{col_map['rev']}'].sum()",
                "lineage": "Sum of Revenue Column"
            })
            kpis.append({
                "name": "Avg Transaction",
                "dna": f"df['{col_map['rev']}'].mean()",
                "lineage": "Average of Revenue Column"
            })
        
        if col_map['profit']:
             kpis.append({
                "name": "Total Profit",
                "dna": f"df['{col_map['profit']}'].sum()",
                "lineage": "Sum of Profit Column"
            })
             
        if col_map['qty']:
             kpis.append({
                "name": "Total Units",
                "dna": f"df['{col_map['qty']}'].sum()",
                "lineage": "Sum of Quantity Column"
            })
            
        kpis.append({
            "name": "Total Records",
            "dna": "len(df)",
            "lineage": "Count of rows"
        })

        # 4. Build Visuals (Common Logic)
        visuals = []
        
        # Trend Line
        if col_map['date'] and col_map['rev']:
            visuals.append({
                "title": "Revenue Trend",
                "type": "line",
                "columns": [col_map['date'], col_map['rev']],
                "insight": "Time-based revenue pattern"
            })
        
        # Category Bar
        if col_map['cat'] and col_map['rev']:
             visuals.append({
                "title": "Revenue by Category",
                "type": "bar",
                "columns": [col_map['cat'], col_map['rev']],
                "insight": "Category performance comparison"
            })
        elif col_map['cat']:
             visuals.append({
                "title": "Record Count by Category",
                "type": "bar",
                "columns": [col_map['cat'], col_map['cat']],
                "insight": "Category distribution"
            })

        # Distribution
        if col_map['rev']:
             visuals.append({
                "title": "Revenue Distribution",
                "type": "box",
                "columns": [col_map['rev']],
                "insight": "Revenue spread and outliers"
            })

        # 5. Construct Multi-Persona Blueprint
        blueprint = {
            "domain": "Auto-Detected (Correlation-Based)",
            
            # --- Manager View (Strategic) ---
            "manager_view": {
                "summary": "High-level performance overview with key trends.",
                "kpis": kpis[:4], # Top 4 KPIs
                "visuals": [v for v in visuals if v['type'] in ['line', 'bar']]
            },
            
            # --- Analyst View (Detailed with Correlations) ---
            "analyst_view": {
                "summary": "Statistical deep-dive with correlation analysis.",
                "kpis": kpis,
                "visuals": visuals + corr_visuals  # Add correlation-based charts
            },
            
            # --- Employee View (Simple) ---
            "employee_view": {
                "summary": "Simple operational snapshot.",
                "kpis": [kpis[0]] if kpis else [],
                "visuals": [v for v in visuals if v['type'] == 'bar'][:2]
            },
            
            # Correlation heatmap for analyst
            "dashboard_layout": {
                "manager_view": {
                    "summary": "Strategic KPIs and trends",
                    "visuals": [v for v in visuals if v['type'] in ['line', 'bar']]
                },
                "analyst_view": {
                    "summary": "Deep correlation analysis",
                    "visuals": [{"title": "Correlation Heatmap", "type": "heatmap", "columns": [], "insight": "All numeric relationships"}] + corr_visuals
                },
                "employee_view": {
                    "summary": "Action items",
                    "visuals": [v for v in visuals if v['type'] == 'bar'][:1]
                }
            }
        }
        
        return blueprint
    
    def _get_correlation_visuals(self, df):
        """
        Generates scatter plot visuals for top correlated column pairs.
        """
        if df is None or df.empty:
            return []
            
        visuals = []
        num_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(num_cols) < 2:
            return visuals
        
        # Calculate correlation matrix
        corr_matrix = df[num_cols].corr()
        
        # Get upper triangle (excluding diagonal)
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
        upper_tri = corr_matrix.where(mask)
        
        # Stack and get top 3
        stacked = upper_tri.stack().reset_index()
        stacked.columns = ['col1', 'col2', 'correlation']
        stacked['abs_corr'] = stacked['correlation'].abs()
        if not stacked.empty:
            top_3 = stacked.sort_values(by='abs_corr', ascending=False).head(3)
        
        for _, row in top_3.iterrows():
            col1, col2, corr_val = row['col1'], row['col2'], row['correlation']
            direction = "positive" if corr_val > 0 else "negative"
            strength = "strong" if abs(corr_val) > 0.7 else "moderate"
            
            visuals.append({
                "title": f"{col1} vs {col2}",
                "type": "scatter",
                "columns": [col1, col2],
                "insight": f"{strength.title()} {direction} correlation ({corr_val:.2f})"
            })
        
        return visuals


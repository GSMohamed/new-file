import pandas as pd
import numpy as np
from app.services.chart_advisor_service import suggest_chart_type

class DashboardEngine:
    def build(self, df: pd.DataFrame, persona: str = "manager", can_view_financial: bool = True) -> dict:
        if df is None or df.empty:
            return {"kpis": [], "charts": [], "insights": [], "recommendations": []}

        # Profile the dataset
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        
        # Security: mask financial columns if not allowed
        if not can_view_financial:
            num_cols = [c for c in num_cols if "revenue" not in c.lower() and "salary" not in c.lower()]

        # Generate KPIs
        kpis = [{"title": "إجمالي الصفوف", "value": len(df), "format": "number"}]
        for col in num_cols[:3]:
            kpis.append({"title": f"متوسط {col}", "value": round(df[col].mean(), 2), "format": "number"})

        # Generate Charts using Chart Advisor
        charts = []
        if cat_cols and num_cols:
            cat_col = cat_cols[0]
            num_col = num_cols[0]
            advisor_res = suggest_chart_type(cat_col, num_col, df)
            
            # Aggregate data for frontend
            agg_df = df.groupby(cat_col, as_index=False)[num_col].sum().head(10)
            
            charts.append({
                "title": f"توزيع {num_col} حسب {cat_col}",
                "type": advisor_res["recommended_type"] if advisor_res["recommended_type"] in ["bar", "line"] else "bar",
                "x": agg_df[cat_col].tolist(),
                "y": agg_df[num_col].tolist(),
                "reason": advisor_res["reason_ar"]
            })
            
            # Heatmap of correlations
            if len(num_cols) >= 2:
                corr = df[num_cols].corr()
                charts.append({
                    "title": "مصفوفة الارتباط (Heatmap)",
                    "type": "heatmap",
                    "axes": num_cols,
                    "matrix": corr.fillna(0).values.tolist()
                })
            
        # Insights & Recommendations
        insights = [f"تم تحليل {len(df)} صفاً و {len(df.columns)} عموداً."]
        if len(num_cols) > 0:
            insights.append(f"تم العثور على {len(num_cols)} أعمدة رقمية قابلة للتحليل.")
            
        recommendations = ["راجع الرسوم البيانية لتحديد الاتجاهات."]
        
        return {
            "persona": persona,
            "kpis": kpis,
            "charts": charts,
            "insights": insights,
            "recommendations": recommendations
        }

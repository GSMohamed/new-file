"""
Business Logic Auditor
Detects logical contradictions that statistical methods miss.
Provides interactive fix options for the user.
"""

import pandas as pd
import numpy as np
import streamlit as st
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Contradiction:
    """Represents a detected logical contradiction."""
    rule_name: str
    description: str
    affected_rows: List[int]
    columns_involved: List[str]
    sample_data: pd.DataFrame
    suggested_fix: str
    severity: str  # "high", "medium", "low"


class BusinessLogicAuditor:
    """
    Detects logical contradictions that statistics miss.
    
    Examples:
    - Ship date before order date (temporal impossibility)
    - Age < 0 or Age > 150 (invalid range)
    - Price < Cost (negative margin)
    - End date before start date
    """
    
    # Business Logic Rules
    TEMPORAL_PATTERNS = {
        "order": ["order", "ordered", "purchase", "placed"],
        "ship": ["ship", "shipped", "dispatch", "sent", "delivery", "delivered"],
        "start": ["start", "begin", "from", "created"],
        "end": ["end", "finish", "to", "completed", "closed"]
    }
    
    POSITIVE_ONLY_PATTERNS = ["age", "price", "cost", "quantity", "amount", "salary", "revenue", "count"]
    
    def __init__(self):
        self.contradictions = []
        self.fix_history = []
    
    def detect_contradictions(self, df: pd.DataFrame) -> List[Contradiction]:
        """
        Detects all logical contradictions in the dataframe.
        """
        if df is None or df.empty:
            return []
            
        self.contradictions = []
        
        # 1. Temporal Sequence Violations
        self._check_temporal_sequence(df)
        
        # 2. Positive-Only Value Violations
        self._check_positive_values(df)
        
        # 3. Range Violations (Age, Percentage, etc.)
        self._check_range_violations(df)
        
        # 4. Price vs Cost Violations
        self._check_margin_violations(df)
        
        return self.contradictions
    
    def _check_temporal_sequence(self, df: pd.DataFrame):
        """Check for temporal logic violations (e.g., ship date < order date)."""
        date_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
        
        # Also check object columns that might be dates
        for col in df.select_dtypes(include=['object']).columns:
            try:
                pd.to_datetime(df[col].head(10), errors='raise')
                date_cols.append(col)
            except:
                pass
        
        # Find order/start and ship/end columns
        order_col = None
        ship_col = None
        start_col = None
        end_col = None
        
        for col in date_cols:
            col_lower = col.lower()
            for pattern in self.TEMPORAL_PATTERNS["order"]:
                if pattern in col_lower:
                    order_col = col
                    break
            for pattern in self.TEMPORAL_PATTERNS["ship"]:
                if pattern in col_lower:
                    ship_col = col
                    break
            for pattern in self.TEMPORAL_PATTERNS["start"]:
                if pattern in col_lower:
                    start_col = col
                    break
            for pattern in self.TEMPORAL_PATTERNS["end"]:
                if pattern in col_lower:
                    end_col = col
                    break
        
        # Check Order -> Ship sequence
        if order_col and ship_col:
            self._add_temporal_contradiction(df, order_col, ship_col, "order_ship")
        
        # Check Start -> End sequence
        if start_col and end_col and start_col != order_col:
            self._add_temporal_contradiction(df, start_col, end_col, "start_end")
    
    def _add_temporal_contradiction(self, df: pd.DataFrame, before_col: str, after_col: str, rule_type: str):
        """Helper to add temporal contradiction if found."""
        try:
            # Convert to datetime if needed
            before_dates = pd.to_datetime(df[before_col], errors='coerce')
            after_dates = pd.to_datetime(df[after_col], errors='coerce')
            
            # Find violations
            invalid_mask = after_dates < before_dates
            invalid_indices = df[invalid_mask].index.tolist()
            
            if len(invalid_indices) > 0:
                sample = df.loc[invalid_indices[:5], [before_col, after_col]]
                
                if rule_type == "order_ship":
                    desc = f"تاريخ الشحن ({after_col}) يسبق تاريخ الطلب ({before_col})"
                    desc_en = f"Ship date ({after_col}) is before order date ({before_col})"
                else:
                    desc = f"تاريخ النهاية ({after_col}) يسبق تاريخ البداية ({before_col})"
                    desc_en = f"End date ({after_col}) is before start date ({before_col})"
                
                self.contradictions.append(Contradiction(
                    rule_name="temporal_sequence",
                    description=desc,
                    affected_rows=invalid_indices,
                    columns_involved=[before_col, after_col],
                    sample_data=sample,
                    suggested_fix="swap_dates",
                    severity="high"
                ))
        except Exception as e:
            pass
    
    def _check_positive_values(self, df: pd.DataFrame):
        """Check for negative values in columns that should be positive."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            col_lower = col.lower()
            should_be_positive = any(pattern in col_lower for pattern in self.POSITIVE_ONLY_PATTERNS)
            
            if should_be_positive:
                negative_mask = df[col] < 0
                negative_indices = df[negative_mask].index.tolist()
                
                if len(negative_indices) > 0:
                    sample = df.loc[negative_indices[:5], [col]]
                    
                    self.contradictions.append(Contradiction(
                        rule_name="positive_only",
                        description=f"قيم سالبة في عمود يجب أن يكون موجباً: {col}",
                        affected_rows=negative_indices,
                        columns_involved=[col],
                        sample_data=sample,
                        suggested_fix="absolute_value",
                        severity="medium"
                    ))
    
    def _check_range_violations(self, df: pd.DataFrame):
        """Check for values outside logical ranges (e.g., Age > 150)."""
        for col in df.columns:
            col_lower = col.lower()
            
            # Age check (0-150)
            if "age" in col_lower and df[col].dtype in [np.int64, np.float64]:
                invalid_mask = (df[col] < 0) | (df[col] > 150)
                invalid_indices = df[invalid_mask].index.tolist()
                
                if len(invalid_indices) > 0:
                    self.contradictions.append(Contradiction(
                        rule_name="age_range",
                        description=f"قيم عمر غير منطقية (< 0 أو > 150): {col}",
                        affected_rows=invalid_indices,
                        columns_involved=[col],
                        sample_data=df.loc[invalid_indices[:5], [col]],
                        suggested_fix="replace_with_median",
                        severity="medium"
                    ))
            
            # Percentage check (0-100)
            if ("percent" in col_lower or "pct" in col_lower or "rate" in col_lower) and df[col].dtype in [np.int64, np.float64]:
                invalid_mask = (df[col] < 0) | (df[col] > 100)
                invalid_indices = df[invalid_mask].index.tolist()
                
                if len(invalid_indices) > 0:
                    self.contradictions.append(Contradiction(
                        rule_name="percentage_range",
                        description=f"قيم نسبة مئوية خارج النطاق (< 0 أو > 100): {col}",
                        affected_rows=invalid_indices,
                        columns_involved=[col],
                        sample_data=df.loc[invalid_indices[:5], [col]],
                        suggested_fix="clip_to_range",
                        severity="low"
                    ))
    
    def _check_margin_violations(self, df: pd.DataFrame):
        """Check for price < cost (negative margin)."""
        price_col = None
        cost_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if "price" in col_lower or "sale" in col_lower or "revenue" in col_lower:
                if df[col].dtype in [np.int64, np.float64]:
                    price_col = col
            if "cost" in col_lower or "expense" in col_lower:
                if df[col].dtype in [np.int64, np.float64]:
                    cost_col = col
        
        if price_col and cost_col:
            invalid_mask = df[price_col] < df[cost_col]
            invalid_indices = df[invalid_mask].index.tolist()
            
            if len(invalid_indices) > 0:
                self.contradictions.append(Contradiction(
                    rule_name="negative_margin",
                    description=f"السعر ({price_col}) أقل من التكلفة ({cost_col}) - هامش سالب",
                    affected_rows=invalid_indices,
                    columns_involved=[price_col, cost_col],
                    sample_data=df.loc[invalid_indices[:5], [price_col, cost_col]],
                    suggested_fix="flag_for_review",
                    severity="high"
                ))
    
    def suggest_fix(self, contradiction: Contradiction, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Suggests fixes for a contradiction with context.
        
        Args:
            contradiction: The Contradiction object
            df: The DataFrame for context
            
        Returns:
            Dictionary with fix options and context
        """
        if contradiction.rule_name == "temporal_sequence":
            # Calculate average duration for context
            cols = contradiction.columns_involved
            try:
                before_dates = pd.to_datetime(df[cols[0]], errors='coerce')
                after_dates = pd.to_datetime(df[cols[1]], errors='coerce')
                valid_duration = (after_dates - before_dates).dropna()
                valid_duration = valid_duration[valid_duration > pd.Timedelta(0)]
                avg_duration = valid_duration.mean()
                
                return {
                    "options": ["swap_dates", "fix_by_average", "delete_rows", "ignore"],
                    "context": {
                        "average_duration": str(avg_duration),
                        "affected_count": len(contradiction.affected_rows)
                    }
                }
            except:
                return {"options": ["swap_dates", "delete_rows", "ignore"], "context": {}}
        
        elif contradiction.rule_name == "positive_only":
            return {
                "options": ["absolute_value", "replace_with_zero", "replace_with_median", "delete_rows", "ignore"],
                "context": {"affected_count": len(contradiction.affected_rows)}
            }
        
        elif contradiction.rule_name in ["age_range", "percentage_range"]:
            return {
                "options": ["clip_to_range", "replace_with_median", "delete_rows", "ignore"],
                "context": {"affected_count": len(contradiction.affected_rows)}
            }
        
        elif contradiction.rule_name == "negative_margin":
            return {
                "options": ["flag_for_review", "delete_rows", "ignore"],
                "context": {"affected_count": len(contradiction.affected_rows)}
            }
        
        return {"options": ["ignore"], "context": {}}
    
    def apply_fix(self, df: pd.DataFrame, contradiction: Contradiction, method: str) -> pd.DataFrame:
        """
        Applies the selected fix to the DataFrame.
        
        Args:
            df: Input DataFrame
            contradiction: The Contradiction to fix
            method: Fix method chosen by user
            
        Returns:
            Fixed DataFrame
        """
        df = df.copy()
        rows = contradiction.affected_rows
        cols = contradiction.columns_involved
        
        if method == "swap_dates":
            # Swap the date columns for affected rows
            df.loc[rows, [cols[0], cols[1]]] = df.loc[rows, [cols[1], cols[0]]].values
        
        elif method == "fix_by_average":
            # Fix using average duration
            try:
                before_dates = pd.to_datetime(df[cols[0]], errors='coerce')
                after_dates = pd.to_datetime(df[cols[1]], errors='coerce')
                valid_duration = (after_dates - before_dates).dropna()
                valid_duration = valid_duration[valid_duration > pd.Timedelta(0)]
                avg_duration = valid_duration.mean()
                
                # Set after_date = before_date + avg_duration
                for row in rows:
                    df.loc[row, cols[1]] = df.loc[row, cols[0]] + avg_duration
            except Exception as e:
                st.warning(f"Could not apply average fix: {e}")
        
        elif method == "absolute_value":
            df.loc[rows, cols[0]] = df.loc[rows, cols[0]].abs()
        
        elif method == "replace_with_zero":
            df.loc[rows, cols[0]] = 0
        
        elif method == "replace_with_median":
            median_val = df[cols[0]].median()
            df.loc[rows, cols[0]] = median_val
        
        elif method == "clip_to_range":
            if contradiction.rule_name == "age_range":
                df.loc[rows, cols[0]] = df.loc[rows, cols[0]].clip(0, 150)
            elif contradiction.rule_name == "percentage_range":
                df.loc[rows, cols[0]] = df.loc[rows, cols[0]].clip(0, 100)
        
        elif method == "delete_rows":
            df = df.drop(index=rows)
        
        elif method == "flag_for_review":
            # Add a flag column
            if "_review_flag" not in df.columns:
                df["_review_flag"] = ""
            df.loc[rows, "_review_flag"] = contradiction.rule_name
        
        # Log the fix
        self.fix_history.append({
            "rule": contradiction.rule_name,
            "method": method,
            "rows_affected": len(rows)
        })
        
        return df
    
    def render_auditor_ui(self, df: pd.DataFrame, lang: str = "ar") -> Optional[pd.DataFrame]:
        """
        Renders the interactive auditor UI in Streamlit.
        
        Args:
            df: DataFrame to audit
            lang: Language code
            
        Returns:
            Fixed DataFrame if user applies fixes, otherwise None
        """
        from modules.i18n import t
        
        st.markdown(f"### {t('logic_auditor_title', lang)}")
        
        # Detect contradictions
        contradictions = self.detect_contradictions(df)
        
        if not contradictions:
            st.success(t("no_contradictions", lang))
            return None
        
        # Show summary
        total_affected = sum(len(c.affected_rows) for c in contradictions)
        st.warning(t("contradictions_found", lang, count=total_affected))
        
        fixed_df = df.copy()
        any_fix_applied = False
        
        for i, contradiction in enumerate(contradictions):
            severity_color = {"high": "🔴", "medium": "🟡", "low": "🟢"}[contradiction.severity]
            
            with st.expander(f"{severity_color} {contradiction.description} ({len(contradiction.affected_rows)} صف)", expanded=(i == 0)):
                # Show sample data
                st.markdown("**عينة من البيانات المتناقضة:**")
                st.dataframe(contradiction.sample_data, use_container_width=True)
                
                # Get fix options
                fix_info = self.suggest_fix(contradiction, df)
                
                # Fix selector
                fix_labels = {
                    "swap_dates": t("fix_swap", lang),
                    "fix_by_average": t("fix_average", lang),
                    "absolute_value": "تحويل لقيمة مطلقة",
                    "replace_with_zero": "استبدال بصفر",
                    "replace_with_median": "استبدال بالوسيط",
                    "clip_to_range": "تحديد النطاق",
                    "delete_rows": t("fix_delete", lang),
                    "flag_for_review": "وضع علامة للمراجعة",
                    "ignore": t("fix_ignore", lang)
                }
                
                options = fix_info["options"]
                option_labels = [fix_labels.get(o, o) for o in options]
                
                selected_label = st.selectbox(
                    t("fix_options", lang),
                    option_labels,
                    key=f"fix_select_{i}"
                )
                
                selected_method = options[option_labels.index(selected_label)]
                
                # Show context if available
                if fix_info.get("context", {}).get("average_duration"):
                    st.info(f"متوسط المدة الطبيعية: {fix_info['context']['average_duration']}")
                
                # Apply button
                if st.button(t("apply_fix", lang), key=f"apply_fix_{i}"):
                    if selected_method != "ignore":
                        fixed_df = self.apply_fix(fixed_df, contradiction, selected_method)
                        any_fix_applied = True
                        st.success(f"✅ تم تطبيق التصحيح: {selected_label}")
                    else:
                        st.info("تم التجاهل.")
        
        if any_fix_applied:
            return fixed_df
        
        return None

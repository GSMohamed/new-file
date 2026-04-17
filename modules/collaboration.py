"""
Collaboration Module
Corporate mode features: Comments, Annotations, and Trust Audit.
"""
import json
from datetime import datetime
from typing import Dict, List, Optional
import streamlit as st
import pandas as pd

# Database imports
from modules.auth import SessionLocal, ChartComment, User


# ============================================
# CHART COMMENTING SYSTEM
# ============================================

class CollaborationEngine:
    """Manages chart annotations and comments for corporate collaboration."""
    
    def __init__(self, user_id: int):
        self.user_id = user_id
    
    def add_comment(self, chart_key: str, comment_text: str) -> bool:
        """Add a comment to a chart."""
        db = SessionLocal()
        try:
            comment = ChartComment(
                user_id=self.user_id,
                chart_key=chart_key,
                comment_text=comment_text
            )
            db.add(comment)
            db.commit()
            return True
        except Exception as e:
            db.rollback()
            return False
        finally:
            db.close()
    
    def get_comments(self, chart_key: str) -> List[Dict]:
        """Get all comments for a specific chart."""
        db = SessionLocal()
        try:
            comments = db.query(ChartComment, User).join(User).filter(
                ChartComment.chart_key == chart_key
            ).order_by(ChartComment.created_at.desc()).all()
            
            return [
                {
                    "id": c.ChartComment.id,
                    "text": c.ChartComment.comment_text,
                    "author": c.User.display_name,
                    "role": c.User.role,
                    "created_at": c.ChartComment.created_at.strftime("%Y-%m-%d %H:%M")
                }
                for c in comments
            ]
        finally:
            db.close()
    
    def get_all_comments(self) -> List[Dict]:
        """Get all comments across all charts."""
        db = SessionLocal()
        try:
            comments = db.query(ChartComment, User).join(User).order_by(
                ChartComment.created_at.desc()
            ).limit(50).all()
            
            return [
                {
                    "id": c.ChartComment.id,
                    "chart_key": c.ChartComment.chart_key,
                    "text": c.ChartComment.comment_text,
                    "author": c.User.display_name,
                    "role": c.User.role,
                    "created_at": c.ChartComment.created_at.strftime("%Y-%m-%d %H:%M")
                }
                for c in comments
            ]
        finally:
            db.close()
    
    def delete_comment(self, comment_id: int) -> bool:
        """Delete a comment (only by owner or admin)."""
        db = SessionLocal()
        try:
            comment = db.query(ChartComment).filter(
                ChartComment.id == comment_id,
                ChartComment.user_id == self.user_id
            ).first()
            
            if comment:
                db.delete(comment)
                db.commit()
                return True
            return False
        except:
            db.rollback()
            return False
        finally:
            db.close()


# ============================================
# TRUST AUDIT / INTEGRITY SCORING
# ============================================

class TrustAudit:
    """Provides data integrity auditing for manager confidence."""
    
    def __init__(self):
        self.audit_log = []
    
    def audit_dataframe(self, df: pd.DataFrame, cleaning_logs: List = None) -> Dict:
        """Perform a comprehensive audit of the dataframe."""
        
        total_cells = df.size
        null_cells = df.isnull().sum().sum()
        completeness = (1 - null_cells / total_cells) * 100 if total_cells > 0 else 0
        
        # Calculate various scores
        scores = {
            "completeness": completeness,
            "uniqueness": self._calculate_uniqueness(df),
            "consistency": self._calculate_consistency(df),
            "validity": self._calculate_validity(df, cleaning_logs)
        }
        
        # Overall trust score
        overall = sum(scores.values()) / len(scores)
        
        return {
            "overall_score": round(overall, 1),
            "scores": scores,
            "status": self._get_status(overall),
            "recommendations": self._get_recommendations(scores)
        }
    
    def _calculate_uniqueness(self, df: pd.DataFrame) -> float:
        """Check for duplicate rows."""
        if len(df) == 0:
            return 100.0
        duplicates = df.duplicated().sum()
        return (1 - duplicates / len(df)) * 100
    
    def _calculate_consistency(self, df: pd.DataFrame) -> float:
        """Check for data type consistency within columns."""
        consistent_cols = 0
        total_cols = len(df.columns)
        
        for col in df.columns:
            # Check if column has consistent types
            if df[col].apply(type).nunique() <= 2:  # Allow for NaN
                consistent_cols += 1
        
        return (consistent_cols / total_cols * 100) if total_cols > 0 else 100.0
    
    def _calculate_validity(self, df: pd.DataFrame, cleaning_logs: List = None) -> float:
        """Estimate validity based on cleaning operations performed."""
        if not cleaning_logs:
            return 85.0  # Default if no logs
        
        # More cleaning steps = better validity (up to a point)
        cleaning_count = len(cleaning_logs)
        return min(70 + cleaning_count * 5, 100.0)
    
    def _get_status(self, score: float) -> str:
        """Get status label based on score."""
        if score >= 90:
            return "Excellent"
        elif score >= 75:
            return "Good"
        elif score >= 60:
            return "Moderate"
        else:
            return "Needs Attention"
    
    def _get_recommendations(self, scores: Dict) -> List[str]:
        """Generate recommendations based on scores."""
        recommendations = []
        
        if scores.get("completeness", 100) < 80:
            recommendations.append("تحقق من القيم المفقودة في البيانات.")
        if scores.get("uniqueness", 100) < 90:
            recommendations.append("توجد صفوف مكررة قد تؤثر على التحليل.")
        if scores.get("consistency", 100) < 85:
            recommendations.append("بعض الأعمدة تحتوي على أنواع بيانات مختلطة.")
        
        if not recommendations:
            recommendations.append("البيانات في حالة ممتازة!")
        
        return recommendations


# ============================================
# STREAMLIT UI COMPONENTS
# ============================================

def render_comment_section(collab: CollaborationEngine, chart_key: str, can_add: bool = True):
    """Render a comment section for a chart."""
    comments = collab.get_comments(chart_key)
    
    # Add comment form
    if can_add:
        with st.expander("💬 إضافة تعليق", expanded=False):
            new_comment = st.text_area("اكتب تعليقك هنا...", key=f"comment_input_{chart_key}")
            if st.button("إرسال", key=f"submit_comment_{chart_key}"):
                if new_comment.strip():
                    if collab.add_comment(chart_key, new_comment):
                        st.success("تم إضافة التعليق!")
                        st.rerun()
                    else:
                        st.error("فشل في إضافة التعليق.")
    
    # Display comments
    if comments:
        st.markdown("#### 📋 التعليقات")
        for comment in comments:
            role_colors = {
                "manager": "#3b82f6",
                "analyst": "#8b5cf6",
                "employee": "#10b981"
            }
            role_color = role_colors.get(comment['role'], "#64748b")
            
            st.markdown(f"""
            <div style="background: rgba(15, 23, 42, 0.6); border-left: 3px solid {role_color}; 
                        padding: 12px; margin: 8px 0; border-radius: 0 8px 8px 0;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="font-weight: 600; color: {role_color};">👤 {comment['author']}</span>
                    <span style="font-size: 0.75rem; color: #64748b;">{comment['created_at']}</span>
                </div>
                <p style="color: #e2e8f0; margin: 0; direction: rtl;">{comment['text']}</p>
            </div>
            """, unsafe_allow_html=True)


def render_trust_gauge_premium(audit_result: Dict):
    """Render a premium trust score gauge."""
    score = audit_result.get("overall_score", 0)
    status = audit_result.get("status", "Unknown")
    
    # Color based on score
    if score >= 90:
        color = "#10b981"
        glow = "rgba(16, 185, 129, 0.5)"
    elif score >= 75:
        color = "#3b82f6"
        glow = "rgba(59, 130, 246, 0.5)"
    elif score >= 60:
        color = "#f59e0b"
        glow = "rgba(245, 158, 11, 0.5)"
    else:
        color = "#ef4444"
        glow = "rgba(239, 68, 68, 0.5)"
    
    # SVG Gauge
    circumference = 2 * 3.14159 * 45
    offset = circumference * (1 - score / 100)
    
    html = f"""
    <div style="display: flex; flex-direction: column; align-items: center; padding: 20px;">
        <svg width="180" height="180" viewBox="0 0 120 120" style="filter: drop-shadow(0 0 20px {glow});">
            <!-- Background Circle -->
            <circle cx="60" cy="60" r="45" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="8"/>
            <!-- Progress Circle -->
            <circle cx="60" cy="60" r="45" fill="none" stroke="{color}" stroke-width="8"
                stroke-linecap="round"
                stroke-dasharray="{circumference}"
                stroke-dashoffset="{offset}"
                transform="rotate(-90 60 60)"
                style="transition: stroke-dashoffset 1s ease-in-out;"/>
            <!-- Center Text -->
            <text x="60" y="55" text-anchor="middle" fill="{color}" font-size="24" font-weight="900" font-family="Inter, sans-serif">{score}%</text>
            <text x="60" y="75" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="600" font-family="Inter, sans-serif" text-transform="uppercase">{status}</text>
        </svg>
        <div style="margin-top: 15px; text-align: center;">
            <div style="font-size: 1.2rem; font-weight: 700; color: #e2e8f0;">🛡️ Data Integrity Audit</div>
            <div style="font-size: 0.85rem; color: #94a3b8;">تم التحقق من سلامة البيانات</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
    
    # Detailed scores
    scores = audit_result.get("scores", {})
    cols = st.columns(4)
    labels = {"completeness": "الاكتمال", "uniqueness": "التفرد", "consistency": "الاتساق", "validity": "الصلاحية"}
    
    for i, (key, label) in enumerate(labels.items()):
        with cols[i]:
            val = scores.get(key, 0)
            st.metric(label, f"{val:.0f}%")
    
    # Recommendations
    recommendations = audit_result.get("recommendations", [])
    if recommendations:
        st.markdown("#### 💡 التوصيات")
        for rec in recommendations:
            st.markdown(f"- {rec}")

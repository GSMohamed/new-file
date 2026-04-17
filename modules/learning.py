"""
Learning Lab Module
Educational features for the Learning/Student mode.
Includes: Simulation Toggle, Why Log, AI Reasoning, A/B Comparison, and Portfolio.
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import streamlit as st
import pandas as pd

# Database imports
from modules.auth import SessionLocal, LearningSession


# ============================================
# AI REASONING LOG
# ============================================

class AIReasoningLog:
    """Tracks and explains AI decisions for educational purposes."""
    
    def __init__(self):
        self.reasoning_history = []
    
    def log_decision(self, decision_type: str, column: str, choice: str, reason: str, alternatives: List[str] = None):
        """Log an AI decision with reasoning."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": decision_type,
            "column": column,
            "choice": choice,
            "reason": reason,
            "alternatives": alternatives or []
        }
        self.reasoning_history.append(entry)
        return entry
    
    def get_chart_reasoning(self, x_col: str, y_col: str, chart_type: str) -> Dict:
        """Generate reasoning for a chart type selection."""
        reasons = {
            "bar": f"تم اختيار Bar Chart لأن {x_col} من نوع الفئات (Categorical) و{y_col} قيمة رقمية.",
            "line": f"تم اختيار Line Chart لأن {x_col} يحتوي على بيانات زمنية متسلسلة.",
            "area": f"تم اختيار Area Chart لإظهار التراكم الزمني للقيم في {y_col}.",
            "pie": f"تم اختيار Pie Chart لإظهار توزيع النسب عبر قيم {x_col}.",
            "scatter": f"تم اختيار Scatter Plot لاستكشاف العلاقة بين {x_col} و{y_col}.",
            "histogram": f"تم اختيار Histogram لعرض توزيع القيم الرقمية في {x_col}.",
            "box": f"تم اختيار Box Plot للكشف عن القيم الشاذة في {y_col}."
        }
        
        return {
            "chart_type": chart_type,
            "reason_ar": reasons.get(chart_type, "اختيار تلقائي بناءً على نوع البيانات."),
            "pseudocode": f"""
IF column({x_col}).dtype == 'datetime':
    RETURN 'line' or 'area'
ELIF column({x_col}).unique_count < 15:
    IF column({y_col}).dtype == 'numeric':
        RETURN 'bar'
    ELSE:
        RETURN 'pie'
ELSE:
    RETURN 'scatter' or 'histogram'
"""
        }
    
    def evaluate_user_choice(self, user_choice: str, ai_choice: str, context: str) -> Dict:
        """Compare user choice vs AI choice and provide feedback."""
        is_correct = user_choice.lower() == ai_choice.lower()
        
        feedback_map = {
            ("bar", "line"): "رسوم الأعمدة مناسبة للمقارنة، لكن رسم الخط أفضل لإظهار الاتجاهات الزمنية.",
            ("line", "bar"): "رسم الخط ممتاز للاتجاهات، لكن هذه البيانات ليست متسلسلة زمنياً.",
            ("pie", "bar"): "رسم الفطيرة جيد للنسب، لكن الأعمدة أفضل للمقارنة الدقيقة.",
            ("area", "line"): "أحسنت! رسم المساحة (Area) ممتاز لإظهار التراكم الزمني للبيانات.",
            ("scatter", "bar"): "Scatter plot مفيد للعلاقات، لكن هذه البيانات فئوية وليست ثنائية رقمية."
        }
        
        if is_correct:
            return {
                "correct": True,
                "feedback_ar": "✅ أحسنت! اختيارك يتوافق مع المنطق الإحصائي الأمثل.",
                "feedback_en": "Excellent! Your choice matches the optimal statistical logic."
            }
        else:
            key = (user_choice.lower(), ai_choice.lower())
            specific_feedback = feedback_map.get(key, f"الذكاء الاصطناعي يقترح {ai_choice} لهذا النوع من البيانات.")
            return {
                "correct": False,
                "feedback_ar": f"💡 {specific_feedback}",
                "feedback_en": f"The AI suggests {ai_choice} for this data type.",
                "ai_recommendation": ai_choice
            }


# ============================================
# SIMULATION ENGINE
# ============================================

class SimulationEngine:
    """Allows users to override column types and see the impact."""
    
    def __init__(self):
        self.overrides = {}  # {column_name: new_dtype}
        self.original_dtypes = {}
    
    def capture_original_dtypes(self, df: pd.DataFrame):
        """Store original dtypes for comparison."""
        self.original_dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}
    
    def apply_override(self, column: str, new_type: str):
        """Apply a dtype override."""
        self.overrides[column] = new_type
    
    def clear_override(self, column: str):
        """Remove override for a column."""
        if column in self.overrides:
            del self.overrides[column]
    
    def get_simulated_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply all overrides to create a simulated DataFrame."""
        sim_df = df.copy()
        
        for col, new_type in self.overrides.items():
            if col not in sim_df.columns:
                continue
            try:
                if new_type == "numeric":
                    sim_df[col] = pd.to_numeric(sim_df[col], errors='coerce')
                elif new_type == "category":
                    sim_df[col] = sim_df[col].astype('category')
                elif new_type == "datetime":
                    sim_df[col] = pd.to_datetime(sim_df[col], errors='coerce')
                elif new_type == "string":
                    sim_df[col] = sim_df[col].astype(str)
            except Exception:
                pass
        
        return sim_df
    
    def get_impact_report(self, df: pd.DataFrame) -> List[Dict]:
        """Generate a report of the impact of all overrides."""
        impacts = []
        sim_df = self.get_simulated_df(df)
        
        for col, new_type in self.overrides.items():
            original_type = self.original_dtypes.get(col, "unknown")
            
            # Check chartability change
            original_chartable = self._is_chartable(df, col, original_type)
            new_chartable = self._is_chartable(sim_df, col, new_type)
            
            impacts.append({
                "column": col,
                "original_type": original_type,
                "new_type": new_type,
                "was_chartable": original_chartable,
                "now_chartable": new_chartable,
                "impact": self._describe_impact(original_type, new_type)
            })
        
        return impacts
    
    def _is_chartable(self, df: pd.DataFrame, col: str, dtype: str) -> bool:
        """Check if column is suitable for charting."""
        if col not in df.columns:
            return False
        if df[col].nunique() <= 1:
            return False
        if df[col].nunique() == len(df):
            return False
        return True
    
    def _describe_impact(self, old: str, new: str) -> str:
        """Describe the impact of a type change."""
        impacts = {
            ("object", "numeric"): "تحويل النص إلى أرقام يسمح بحساب المجموع والمتوسط.",
            ("object", "category"): "تحويل النص إلى فئات يحسن أداء الذاكرة للقيم المتكررة.",
            ("object", "datetime"): "تحويل النص إلى تاريخ يتيح تحليل الاتجاهات الزمنية.",
            ("float64", "category"): "تحويل الإعدادات العشرية إلى فئات قد يفقد الدقة الرقمية.",
            ("int64", "string"): "تحويل الأرقام إلى نص يمنع العمليات الحسابية.",
        }
        return impacts.get((old, new), f"تغيير من {old} إلى {new}")


# ============================================
# LEARNING PORTFOLIO MANAGER
# ============================================

class PortfolioManager:
    """Manages saved learning sessions for students."""
    
    def __init__(self, user_id: int):
        self.user_id = user_id
    
    def save_session(self, session_name: str, file_name: str, state: Dict) -> bool:
        """Save a learning session to the database."""
        db = SessionLocal()
        try:
            session = LearningSession(
                user_id=self.user_id,
                session_name=session_name,
                file_name=file_name,
                state_json=json.dumps(state, default=str)
            )
            db.add(session)
            db.commit()
            return True
        except Exception as e:
            db.rollback()
            return False
        finally:
            db.close()
    
    def get_sessions(self) -> List[Dict]:
        """Get all saved sessions for the user."""
        db = SessionLocal()
        try:
            sessions = db.query(LearningSession).filter(
                LearningSession.user_id == self.user_id
            ).order_by(LearningSession.updated_at.desc()).all()
            
            return [
                {
                    "id": s.id,
                    "name": s.session_name,
                    "file": s.file_name,
                    "created": s.created_at.strftime("%Y-%m-%d %H:%M"),
                    "updated": s.updated_at.strftime("%Y-%m-%d %H:%M")
                }
                for s in sessions
            ]
        finally:
            db.close()
    
    def load_session(self, session_id: int) -> Optional[Dict]:
        """Load a specific session's state."""
        db = SessionLocal()
        try:
            session = db.query(LearningSession).filter(
                LearningSession.id == session_id,
                LearningSession.user_id == self.user_id
            ).first()
            
            if session and session.state_json:
                return json.loads(session.state_json)
            return None
        finally:
            db.close()
    
    def delete_session(self, session_id: int) -> bool:
        """Delete a saved session."""
        db = SessionLocal()
        try:
            session = db.query(LearningSession).filter(
                LearningSession.id == session_id,
                LearningSession.user_id == self.user_id
            ).first()
            
            if session:
                db.delete(session)
                db.commit()
                return True
            return False
        except:
            db.rollback()
            return False
        finally:
            db.close()


# ============================================
# STREAMLIT UI COMPONENTS
# ============================================

def render_why_log(reasoning: Dict):
    """Render an AI reasoning explanation card."""
    html = f"""
    <div style="background: linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(139, 92, 246, 0.1));
                border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 12px; padding: 16px; margin: 10px 0;">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
            <span style="font-size: 1.2rem;">🧠</span>
            <span style="font-weight: 700; color: #e2e8f0;">لماذا هذا الاختيار؟</span>
        </div>
        <p style="color: #94a3b8; font-size: 0.9rem; margin-bottom: 12px; direction: rtl;">
            {reasoning.get('reason_ar', 'تحليل تلقائي')}
        </p>
        <details style="cursor: pointer;">
            <summary style="color: #3b82f6; font-size: 0.85rem;">📜 عرض الكود المنطقي (Pseudocode)</summary>
            <pre style="background: rgba(0,0,0,0.3); padding: 12px; border-radius: 8px; 
                        font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; color: #10b981;
                        margin-top: 8px; overflow-x: auto;">
{reasoning.get('pseudocode', '# No code available')}
            </pre>
        </details>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_feedback_card(feedback: Dict):
    """Render feedback on user's chart choice."""
    is_correct = feedback.get('correct', False)
    
    if is_correct:
        bg = "rgba(16, 185, 129, 0.15)"
        border = "#10b981"
        icon = "✅"
    else:
        bg = "rgba(245, 158, 11, 0.15)"
        border = "#f59e0b"
        icon = "💡"
    
    html = f"""
    <div style="background: {bg}; border: 1px solid {border}; border-radius: 12px; 
                padding: 16px; margin: 10px 0; direction: rtl;">
        <div style="display: flex; align-items: center; gap: 8px;">
            <span style="font-size: 1.3rem;">{icon}</span>
            <span style="font-weight: 600; color: #e2e8f0;">{feedback.get('feedback_ar', '')}</span>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_column_dna_card(col_name: str, col_type: str, description: str):
    """Render a column DNA identity card."""
    type_colors = {
        "Identifier": ("#ef4444", "🔑"),
        "Category": ("#8b5cf6", "📂"),
        "Value": ("#10b981", "📊"),
        "DateTime": ("#3b82f6", "📅"),
        "Text": ("#f59e0b", "📝")
    }
    
    color, icon = type_colors.get(col_type, ("#64748b", "❓"))
    
    html = f"""
    <div style="background: rgba(15, 23, 42, 0.8); border: 1px solid {color}40; 
                border-left: 4px solid {color}; border-radius: 8px; padding: 12px; margin: 8px 0;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <span style="font-weight: 600; color: #e2e8f0;">{icon} {col_name}</span>
                <span style="background: {color}30; color: {color}; padding: 2px 8px; 
                             border-radius: 12px; font-size: 0.75rem; margin-left: 8px;">
                    {col_type}
                </span>
            </div>
        </div>
        <p style="color: #94a3b8; font-size: 0.8rem; margin-top: 6px; margin-bottom: 0;">
            {description}
        </p>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_ab_comparison(user_chart, ai_chart, user_choice: str, ai_choice: str):
    """Render side-by-side comparison of user vs AI chart."""
    st.markdown("### 🔄 مقارنة A/B: اختيارك ↔ اختيار الذكاء الاصطناعي")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(59, 130, 246, 0.1); 
                    border-radius: 8px; margin-bottom: 10px;">
            <span style="font-weight: 600; color: #3b82f6;">👤 اختيارك: {user_choice}</span>
        </div>
        """, unsafe_allow_html=True)
        if user_chart:
            st.plotly_chart(user_chart, use_container_width=True, key="ab_user")
    
    with col2:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(139, 92, 246, 0.1); 
                    border-radius: 8px; margin-bottom: 10px;">
            <span style="font-weight: 600; color: #8b5cf6;">🤖 اقتراح AI: {ai_choice}</span>
        </div>
        """, unsafe_allow_html=True)
        if ai_chart:
            st.plotly_chart(ai_chart, use_container_width=True, key="ab_ai")


def render_portfolio_sidebar(portfolio: PortfolioManager):
    """Render the learning portfolio in the sidebar."""
    st.markdown("### 📚 سجل التعلم")
    
    sessions = portfolio.get_sessions()
    
    if not sessions:
        st.info("لم تقم بحفظ أي جلسات تعلم بعد.")
        return None
    
    for session in sessions[:5]:  # Show last 5
        with st.container():
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{session['name']}**")
                st.caption(f"📁 {session['file']} • {session['updated']}")
            with col2:
                if st.button("📂", key=f"load_{session['id']}"):
                    return session['id']
    
    return None

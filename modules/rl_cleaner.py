"""
RL Smart Cleaner — Reinforcement Learning for Data Cleaning
Research Source: ReClean (TU Delft 2024) — RL-based automated data repair
Uses Q-Learning to learn optimal cleaning strategy for each dataset.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
from dataclasses import dataclass, field
import warnings
warnings.filterwarnings('ignore')


@dataclass
class CleaningAction:
    """A data cleaning action."""
    name: str
    description: str
    category: str  # 'missing', 'outlier', 'format', 'duplicate'


@dataclass
class RLCleaningResult:
    """Result of RL-based cleaning."""
    original_shape: Tuple[int, int]
    cleaned_shape: Tuple[int, int]
    actions_taken: List[Dict[str, Any]]
    quality_before: float
    quality_after: float
    quality_improvement: float
    reward_history: List[float]
    strategy_summary: str


# === Available Cleaning Actions ===
CLEANING_ACTIONS = [
    CleaningAction("drop_nulls", "Drop rows with >50% missing values", "missing"),
    CleaningAction("fill_mean", "Fill numeric nulls with column mean", "missing"),
    CleaningAction("fill_median", "Fill numeric nulls with column median", "missing"),
    CleaningAction("fill_mode", "Fill categorical nulls with mode", "missing"),
    CleaningAction("fill_forward", "Forward-fill missing values", "missing"),
    CleaningAction("clip_iqr", "Clip outliers using IQR method", "outlier"),
    CleaningAction("winsorize", "Winsorize extremes (1st/99th percentile)", "outlier"),
    CleaningAction("log_transform", "Log-transform skewed columns", "outlier"),
    CleaningAction("remove_duplicates", "Remove exact duplicate rows", "duplicate"),
    CleaningAction("strip_whitespace", "Strip whitespace from text columns", "format"),
    CleaningAction("standardize_case", "Lowercase text columns", "format"),
    CleaningAction("fix_dtypes", "Auto-fix column data types", "format"),
]


class DataQualityScorer:
    """Score data quality on multiple dimensions."""

    def score(self, df: pd.DataFrame) -> float:
        """
        Calculate composite data quality score (0-1).
        Higher = better quality.
        """
        scores = []

        # 1. Completeness (no nulls)
        completeness = 1 - (df.isnull().sum().sum() / (df.shape[0] * df.shape[1] + 1e-10))
        scores.append(completeness * 0.3)

        # 2. No duplicates
        dup_rate = df.duplicated().sum() / (len(df) + 1e-10)
        uniqueness = 1 - dup_rate
        scores.append(uniqueness * 0.15)

        # 3. No extreme outliers
        num_cols = df.select_dtypes(include=['number']).columns
        if len(num_cols) > 0:
            outlier_pcts = []
            for col in num_cols:
                q1 = df[col].quantile(0.25)
                q3 = df[col].quantile(0.75)
                iqr = q3 - q1
                outliers = ((df[col] < q1 - 3 * iqr) | (df[col] > q3 + 3 * iqr)).sum()
                outlier_pcts.append(outliers / (len(df) + 1e-10))
            no_outliers = 1 - np.mean(outlier_pcts)
        else:
            no_outliers = 1.0
        scores.append(no_outliers * 0.2)

        # 4. Consistency (low skewness)
        if len(num_cols) > 0:
            skewness = df[num_cols].skew().abs().mean()
            consistency = 1 / (1 + skewness / 5)
        else:
            consistency = 1.0
        scores.append(consistency * 0.15)

        # 5. Column type validity
        obj_cols = df.select_dtypes(include=['object']).columns
        type_score = 1.0
        for col in obj_cols:
            # Check if numeric strings
            numeric_pct = pd.to_numeric(df[col], errors='coerce').notna().mean()
            if numeric_pct > 0.8:
                type_score -= 0.1
        type_score = max(0, type_score)
        scores.append(type_score * 0.2)

        return sum(scores)

    def detailed_scores(self, df: pd.DataFrame) -> Dict[str, float]:
        """Get detailed quality breakdown."""
        completeness = 1 - (df.isnull().sum().sum() / (df.shape[0] * df.shape[1] + 1e-10))
        dup_rate = df.duplicated().sum() / (len(df) + 1e-10)

        return {
            "completeness": completeness,
            "uniqueness": 1 - dup_rate,
            "overall": self.score(df)
        }


class QLearningAgent:
    """
    Q-Learning agent for selecting optimal cleaning actions.
    State = data quality features; Action = cleaning operation.
    """

    def __init__(self, n_actions: int, learning_rate: float = 0.3,
                 discount: float = 0.9, epsilon: float = 0.3):
        self.n_actions = n_actions
        self.lr = learning_rate
        self.gamma = discount
        self.epsilon = epsilon
        self.q_table: Dict[str, np.ndarray] = {}
        self.reward_history = []

    def _state_key(self, state: Dict[str, float]) -> str:
        """Convert state dict to hashable key."""
        # Discretize state features
        key_parts = []
        for k, v in sorted(state.items()):
            bucket = int(v * 10)  # 10 buckets
            key_parts.append(f"{k}:{bucket}")
        return "|".join(key_parts)

    def get_q_values(self, state: Dict[str, float]) -> np.ndarray:
        """Get Q-values for a state."""
        key = self._state_key(state)
        if key not in self.q_table:
            self.q_table[key] = np.zeros(self.n_actions)
        return self.q_table[key]

    def choose_action(self, state: Dict[str, float],
                      available_actions: List[int]) -> int:
        """Choose action using epsilon-greedy policy."""
        if not available_actions:
            return 0

        if np.random.random() < self.epsilon:
            return np.random.choice(available_actions)

        q_values = self.get_q_values(state)
        available_q = [(a, q_values[a]) for a in available_actions]
        return max(available_q, key=lambda x: x[1])[0]

    def update(self, state: Dict, action: int,
               reward: float, next_state: Dict):
        """Update Q-value using Bellman equation."""
        key = self._state_key(state)
        if key not in self.q_table:
            self.q_table[key] = np.zeros(self.n_actions)

        next_q = self.get_q_values(next_state)
        current_q = self.q_table[key][action]

        # Q-Learning update
        self.q_table[key][action] = current_q + self.lr * (
            reward + self.gamma * np.max(next_q) - current_q
        )
        self.reward_history.append(reward)


class RLCleaner:
    """
    RL-based Smart Data Cleaner.
    Uses Q-Learning to discover optimal cleaning strategy.
    """

    def __init__(self, max_episodes: int = 5, max_steps: int = 8):
        self.max_episodes = max_episodes
        self.max_steps = max_steps
        self.scorer = DataQualityScorer()
        self.agent = QLearningAgent(n_actions=len(CLEANING_ACTIONS))

    def clean(self, df: pd.DataFrame) -> RLCleaningResult:
        """
        Run RL cleaning pipeline.
        Multiple episodes to learn, then execute best strategy.
        """
        original_shape = df.shape
        quality_before = self.scorer.score(df)

        # === Training Phase ===
        best_actions = []
        best_quality = quality_before

        for episode in range(self.max_episodes):
            df_copy = df.copy()
            episode_actions = []
            used_actions = set()

            for step in range(self.max_steps):
                state = self.scorer.detailed_scores(df_copy)
                available = [i for i in range(len(CLEANING_ACTIONS))
                            if i not in used_actions]

                if not available:
                    break

                action_idx = self.agent.choose_action(state, available)
                used_actions.add(action_idx)

                action = CLEANING_ACTIONS[action_idx]
                q_before = self.scorer.score(df_copy)

                # Apply action
                df_copy = self._apply_action(df_copy, action)

                q_after = self.scorer.score(df_copy)
                reward = (q_after - q_before) * 10  # Scale reward

                next_state = self.scorer.detailed_scores(df_copy)
                self.agent.update(state, action_idx, reward, next_state)

                if reward > 0:
                    episode_actions.append({
                        "action": action.name,
                        "description": action.description,
                        "category": action.category,
                        "quality_delta": q_after - q_before,
                        "reward": reward
                    })

            final_quality = self.scorer.score(df_copy)
            if final_quality > best_quality:
                best_quality = final_quality
                best_actions = episode_actions

        # Decay epsilon for exploitation
        self.agent.epsilon *= 0.7

        # === Execution Phase: Apply best strategy ===
        df_clean = df.copy()
        final_actions = []

        for act_info in best_actions:
            action = next(a for a in CLEANING_ACTIONS if a.name == act_info['action'])
            df_clean = self._apply_action(df_clean, action)
            final_actions.append(act_info)

        quality_after = self.scorer.score(df_clean)
        improvement = quality_after - quality_before

        strategy = self._summarize_strategy(final_actions, quality_before, quality_after)

        return RLCleaningResult(
            original_shape=original_shape,
            cleaned_shape=df_clean.shape,
            actions_taken=final_actions,
            quality_before=quality_before,
            quality_after=quality_after,
            quality_improvement=improvement,
            reward_history=self.agent.reward_history,
            strategy_summary=strategy
        ), df_clean

    def _apply_action(self, df: pd.DataFrame, action: CleaningAction) -> pd.DataFrame:
        """Apply a cleaning action to the DataFrame."""
        df = df.copy()
        num_cols = df.select_dtypes(include=['number']).columns
        obj_cols = df.select_dtypes(include=['object']).columns

        try:
            if action.name == "drop_nulls":
                threshold = len(df.columns) * 0.5
                df = df.dropna(thresh=int(threshold))

            elif action.name == "fill_mean":
                for col in num_cols:
                    df[col] = df[col].fillna(df[col].mean())

            elif action.name == "fill_median":
                for col in num_cols:
                    df[col] = df[col].fillna(df[col].median())

            elif action.name == "fill_mode":
                for col in obj_cols:
                    mode = df[col].mode()
                    if len(mode) > 0:
                        df[col] = df[col].fillna(mode[0])

            elif action.name == "fill_forward":
                df = df.ffill()

            elif action.name == "clip_iqr":
                for col in num_cols:
                    q1 = df[col].quantile(0.25)
                    q3 = df[col].quantile(0.75)
                    iqr = q3 - q1
                    df[col] = df[col].clip(q1 - 1.5 * iqr, q3 + 1.5 * iqr)

            elif action.name == "winsorize":
                for col in num_cols:
                    p1 = df[col].quantile(0.01)
                    p99 = df[col].quantile(0.99)
                    df[col] = df[col].clip(p1, p99)

            elif action.name == "log_transform":
                for col in num_cols:
                    if (df[col] > 0).all() and df[col].skew() > 2:
                        df[col] = np.log1p(df[col])

            elif action.name == "remove_duplicates":
                df = df.drop_duplicates()

            elif action.name == "strip_whitespace":
                for col in obj_cols:
                    df[col] = df[col].str.strip()

            elif action.name == "standardize_case":
                for col in obj_cols:
                    df[col] = df[col].str.lower()

            elif action.name == "fix_dtypes":
                for col in obj_cols:
                    converted = pd.to_numeric(df[col], errors='coerce')
                    if converted.notna().mean() > 0.8:
                        df[col] = converted
        except:
            pass

        return df

    def _summarize_strategy(self, actions: List[Dict], q_before: float,
                            q_after: float) -> str:
        """Generate strategy summary."""
        if not actions:
            return "✅ البيانات بجودة عالية — لا حاجة لتنظيف إضافي."

        summary = f"🧠 RL Agent Strategy (Quality: {q_before:.2f} → {q_after:.2f}):\n"
        for i, act in enumerate(actions, 1):
            delta = act['quality_delta']
            icon = "📈" if delta > 0 else "➡️"
            summary += f"  {i}. {icon} {act['description']} (+{delta:.4f})\n"
        return summary


def render_rl_cleaner_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render RL Smart Cleaner UI in Streamlit."""
    import streamlit as st
    import plotly.express as px
    import plotly.graph_objects as go

    st.markdown("""
    <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(79, 70, 229, 0.1) 100%);
                border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 16px; padding: 1.5rem; margin-bottom: 1.5rem;">
        <h3 style="margin:0; background: linear-gradient(135deg, #6366f1, #4f46e5);
                   -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            🧠 RL Smart Cleaner — تنظيف ذكي بالتعلم المعزز
        </h3>
        <p style="color: #94a3b8; margin: 0.5rem 0 0 0; font-size: 0.9rem;">
            مستوحى من ReClean (TU Delft 2024) — Q-Learning يختار أفضل استراتيجية تنظيف
        </p>
    </div>
    """, unsafe_allow_html=True)

    if df is None or df.empty:
        st.warning("⚠️ لا توجد بيانات")
        return

    # Show current quality
    scorer = DataQualityScorer()
    current_quality = scorer.score(df)
    detailed = scorer.detailed_scores(df)

    q_cols = st.columns(3)
    with q_cols[0]:
        st.metric("📊 جودة البيانات" if lang == "ar" else "Data Quality",
                  f"{current_quality*100:.1f}%")
    with q_cols[1]:
        st.metric("✅ اكتمال" if lang == "ar" else "Completeness",
                  f"{detailed['completeness']*100:.1f}%")
    with q_cols[2]:
        st.metric("🔁 تفرد" if lang == "ar" else "Uniqueness",
                  f"{detailed['uniqueness']*100:.1f}%")

    col1, col2 = st.columns(2)
    with col1:
        episodes = st.slider("🔄 عدد حلقات التعلم" if lang == "ar" else "Training Episodes",
                              1, 15, 5, key="rl_episodes")
    with col2:
        max_steps = st.slider("📶 خطوات لكل حلقة" if lang == "ar" else "Steps per Episode",
                              3, 12, 8, key="rl_steps")

    if st.button("🧠 تشغيل RL Cleaner" if lang == "ar" else "🧠 Run RL Cleaner",
                  use_container_width=True, key="rl_run"):
        cleaner = RLCleaner(max_episodes=episodes, max_steps=max_steps)

        with st.spinner("🤖 الـ Agent يتعلم أفضل استراتيجية..." if lang == "ar"
                        else "🤖 Agent learning optimal strategy..."):
            result, df_clean = cleaner.clean(df)

        # Results
        st.success(result.strategy_summary)

        # Before/After comparison
        res_cols = st.columns(2)
        with res_cols[0]:
            st.markdown("""
            <div style="background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3);
                        border-radius: 12px; padding: 1rem; text-align: center;">
                <div style="font-size: 0.8rem; color: #94a3b8;">قبل التنظيف</div>
                <div style="font-size: 2rem; font-weight: 800; color: #ef4444;">
                    {:.1f}%
                </div>
                <div style="font-size: 0.75rem; color: #64748b;">{}</div>
            </div>
            """.format(result.quality_before * 100,
                       f"{result.original_shape[0]} rows × {result.original_shape[1]} cols"),
            unsafe_allow_html=True)

        with res_cols[1]:
            st.markdown("""
            <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3);
                        border-radius: 12px; padding: 1rem; text-align: center;">
                <div style="font-size: 0.8rem; color: #94a3b8;">بعد التنظيف</div>
                <div style="font-size: 2rem; font-weight: 800; color: #10b981;">
                    {:.1f}%
                </div>
                <div style="font-size: 0.75rem; color: #64748b;">{}</div>
            </div>
            """.format(result.quality_after * 100,
                       f"{result.cleaned_shape[0]} rows × {result.cleaned_shape[1]} cols"),
            unsafe_allow_html=True)

        # Actions taken
        if result.actions_taken:
            st.markdown("### 🎬 الإجراءات المتخذة" if lang == "ar" else "### 🎬 Actions Taken")
            for i, act in enumerate(result.actions_taken, 1):
                delta = act['quality_delta']
                icon = "📈" if delta > 0 else "➡️"
                st.markdown(f"""
                <div style="background: rgba(30, 41, 59, 0.4);
                            border-left: 3px solid {'#10b981' if delta > 0 else '#64748b'};
                            border-radius: 8px; padding: 10px; margin-bottom: 6px;">
                    <strong>{icon} Step {i}:</strong> {act['description']}
                    <span style="color: #94a3b8;"> | Δ Quality: {delta:+.4f}</span>
                </div>
                """, unsafe_allow_html=True)

        # Reward history chart
        if result.reward_history:
            st.markdown("### 📈 منحنى التعلم" if lang == "ar" else "### 📈 Learning Curve")
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                y=result.reward_history,
                mode='lines+markers',
                line=dict(color='#8b5cf6', width=2),
                marker=dict(size=4)
            ))
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                xaxis_title="Step",
                yaxis_title="Reward",
                font=dict(family="Inter"),
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)

        # Offer to apply
        if st.button("✅ تطبيق التنظيف" if lang == "ar" else "✅ Apply Cleaning",
                      use_container_width=True, key="rl_apply"):
            st.session_state['cleaned_data'] = df_clean
            st.success("✅ تم تطبيق التنظيف الذكي!" if lang == "ar" else "✅ Smart cleaning applied!")
            st.rerun()

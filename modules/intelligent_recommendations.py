"""
Intelligent Recommendation System Module
Personalized AI suggestions, context-aware insights, and smart filters
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
from enum import Enum


class RecommendationType(Enum):
    """Types of recommendations."""
    VISUALIZATION = "visualization"
    ANALYSIS = "analysis"
    METRIC = "metric"
    FILTER = "filter"
    INSIGHT = "insight"
    ALERT = "alert"
    WORKFLOW = "workflow"


@dataclass
class UserPreference:
    """User preference profile."""
    user_id: str
    preference_type: str
    value: Any
    weight: float
    context: Dict[str, Any]
    last_used: datetime
    usage_count: int


@dataclass
class Recommendation:
    """Smart recommendation."""
    recommendation_id: str
    recommendation_type: RecommendationType
    title: str
    description: str
    confidence: float
    context: Dict[str, Any]
    action: Dict[str, Any]
    priority: int  # 1-10
    expires_at: Optional[datetime]
    generated_at: datetime
    user_id: Optional[str]


@dataclass
class ContextSignal:
    """Context signal for recommendation."""
    signal_type: str
    signal_value: Any
    timestamp: datetime
    importance: float


class UserBehaviorTracker:
    """Track and learn from user behavior."""
    
    def __init__(self):
        self.user_actions: Dict[str, List[Dict]] = defaultdict(list)
        self.user_preferences: Dict[str, Dict[str, UserPreference]] = defaultdict(dict)
        self.session_contexts: Dict[str, Dict] = {}
    
    def track_action(self, user_id: str, action_type: str,
                    action_details: Dict, context: Dict):
        """Track user action."""
        action = {
            'action_type': action_type,
            'details': action_details,
            'context': context,
            'timestamp': datetime.now()
        }
        
        self.user_actions[user_id].append(action)
        
        # Learn from action
        self._learn_from_action(user_id, action)
    
    def _learn_from_action(self, user_id: str, action: Dict):
        """Learn preferences from user action."""
        action_type = action['action_type']
        
        if action_type == 'create_chart':
            chart_type = action['details'].get('chart_type')
            if chart_type:
                self._update_preference(
                    user_id, 'preferred_chart_type', chart_type, 0.8
                )
        
        elif action_type == 'apply_filter':
            filter_column = action['details'].get('column')
            if filter_column:
                self._update_preference(
                    user_id, 'frequently_filtered', filter_column, 0.6
                )
        
        elif action_type == 'select_metric':
            metric = action['details'].get('metric')
            if metric:
                self._update_preference(
                    user_id, 'preferred_metrics', metric, 0.7
                )
        
        elif action_type == 'export_data':
            export_format = action['details'].get('format')
            if export_format:
                self._update_preference(
                    user_id, 'preferred_export_format', export_format, 0.5
                )
    
    def _update_preference(self, user_id: str,
                          preference_type: str,
                          value: Any,
                          weight: float):
        """Update user preference."""
        pref_key = f"{preference_type}:{value}"
        
        if pref_key in self.user_preferences[user_id]:
            existing = self.user_preferences[user_id][pref_key]
            existing.weight = (existing.weight + weight) / 2
            existing.usage_count += 1
            existing.last_used = datetime.now()
        else:
            self.user_preferences[user_id][pref_key] = UserPreference(
                user_id=user_id,
                preference_type=preference_type,
                value=value,
                weight=weight,
                context={},
                last_used=datetime.now(),
                usage_count=1
            )
    
    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user behavior profile."""
        actions = self.user_actions.get(user_id, [])
        preferences = self.user_preferences.get(user_id, {})
        
        if not actions:
            return {'is_new_user': True}
        
        # Analyze preferences
        chart_prefs = [p for p in preferences.values() 
                      if p.preference_type == 'preferred_chart_type']
        metric_prefs = [p for p in preferences.values()
                       if p.preference_type == 'preferred_metrics']
        
        return {
            'is_new_user': False,
            'total_actions': len(actions),
            'action_breakdown': self._breakdown_actions(actions),
            'top_chart_types': sorted(chart_prefs, key=lambda x: x.weight, reverse=True)[:3],
            'top_metrics': sorted(metric_prefs, key=lambda x: x.weight, reverse=True)[:5],
            'active_hours': self._get_active_hours(actions),
            'common_datasets': self._get_common_datasets(actions)
        }
    
    def _breakdown_actions(self, actions: List[Dict]) -> Dict[str, int]:
        """Breakdown actions by type."""
        from collections import Counter
        return dict(Counter(a['action_type'] for a in actions))
    
    def _get_active_hours(self, actions: List[Dict]) -> List[int]:
        """Get most active hours."""
        hours = [a['timestamp'].hour for a in actions]
        from collections import Counter
        return [h for h, _ in Counter(hours).most_common(3)]
    
    def _get_common_datasets(self, actions: List[Dict]) -> List[str]:
        """Get most commonly used datasets."""
        datasets = []
        for action in actions:
            if 'dataset_id' in action['context']:
                datasets.append(action['context']['dataset_id'])
        
        from collections import Counter
        return [d for d, _ in Counter(datasets).most_common(5)]


class ContextAnalyzer:
    """Analyze current context for recommendations."""
    
    def __init__(self):
        self.current_context: Dict[str, ContextSignal] = {}
        self.context_history: List[Dict] = []
    
    def update_context(self, signal: ContextSignal):
        """Update current context with new signal."""
        self.current_context[signal.signal_type] = signal
        self.context_history.append({
            'signal_type': signal.signal_type,
            'signal_value': signal.signal_value,
            'timestamp': signal.timestamp
        })
    
    def analyze_data_context(self, df: pd.DataFrame,
                            dataset_id: str) -> Dict[str, ContextSignal]:
        """Analyze data context."""
        signals = {}
        
        # Data size signal
        signals['data_size'] = ContextSignal(
            signal_type='data_size',
            signal_value=len(df),
            timestamp=datetime.now(),
            importance=0.5
        )
        
        # Time series signal
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        if len(datetime_cols) > 0:
            signals['has_time_series'] = ContextSignal(
                signal_type='has_time_series',
                signal_value=True,
                timestamp=datetime.now(),
                importance=0.8
            )
        
        # High cardinality signal
        high_card_cols = [c for c in df.columns 
                         if df[c].dtype == 'object' and df[c].nunique() > 100]
        if high_card_cols:
            signals['high_cardinality'] = ContextSignal(
                signal_type='high_cardinality',
                signal_value=high_card_cols,
                timestamp=datetime.now(),
                importance=0.6
            )
        
        # Missing data signal
        high_null_cols = [c for c in df.columns if df[c].isnull().mean() > 0.2]
        if high_null_cols:
            signals['missing_data'] = ContextSignal(
                signal_type='missing_data',
                signal_value=high_null_cols,
                timestamp=datetime.now(),
                importance=0.7
            )
        
        # Numeric signals
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) >= 3:
            signals['multiple_metrics'] = ContextSignal(
                signal_type='multiple_metrics',
                signal_value=len(numeric_cols),
                timestamp=datetime.now(),
                importance=0.6
            )
        
        # Update current context
        for signal in signals.values():
            self.update_context(signal)
        
        return signals
    
    def get_context_summary(self) -> Dict[str, Any]:
        """Get summary of current context."""
        return {
            'active_signals': list(self.current_context.keys()),
            'high_importance_signals': [
                s.signal_type for s in self.current_context.values()
                if s.importance > 0.7
            ],
            'context_age_minutes': (
                (datetime.now() - min(s.timestamp for s in self.current_context.values())).total_seconds() / 60
                if self.current_context else 0
            )
        }


class RecommendationEngine:
    """Generate intelligent recommendations."""
    
    def __init__(self):
        self.behavior_tracker = UserBehaviorTracker()
        self.context_analyzer = ContextAnalyzer()
        self.recommendation_history: List[Recommendation] = []
        self.recommendation_templates = self._load_templates()
    
    def _load_templates(self) -> Dict[RecommendationType, List[Dict]]:
        """Load recommendation templates."""
        return {
            RecommendationType.VISUALIZATION: [
                {
                    'title': 'Time Series Analysis',
                    'description': 'Explore trends over time',
                    'condition': lambda ctx: 'has_time_series' in ctx,
                    'action': {'type': 'create_chart', 'chart_type': 'line'}
                },
                {
                    'title': 'Correlation Heatmap',
                    'description': 'Visualize relationships between metrics',
                    'condition': lambda ctx: 'multiple_metrics' in ctx,
                    'action': {'type': 'create_chart', 'chart_type': 'heatmap'}
                },
                {
                    'title': 'Distribution Analysis',
                    'description': 'Understand your data distribution',
                    'condition': lambda ctx: True,
                    'action': {'type': 'create_chart', 'chart_type': 'histogram'}
                }
            ],
            RecommendationType.ANALYSIS: [
                {
                    'title': 'Outlier Detection',
                    'description': 'Identify unusual data points',
                    'condition': lambda ctx: 'data_size' in ctx and ctx.get('data_size', 0) > 100,
                    'action': {'type': 'run_analysis', 'analysis': 'outlier_detection'}
                },
                {
                    'title': 'Segmentation Analysis',
                    'description': 'Group similar data points',
                    'condition': lambda ctx: True,
                    'action': {'type': 'run_analysis', 'analysis': 'clustering'}
                }
            ],
            RecommendationType.FILTER: [
                {
                    'title': 'Date Range Filter',
                    'description': 'Filter by time period',
                    'condition': lambda ctx: 'has_time_series' in ctx,
                    'action': {'type': 'apply_filter', 'filter_type': 'date_range'}
                },
                {
                    'title': 'Top N Filter',
                    'description': 'Show top values',
                    'condition': lambda ctx: True,
                    'action': {'type': 'apply_filter', 'filter_type': 'top_n'}
                }
            ],
            RecommendationType.ALERT: [
                {
                    'title': 'Missing Data Alert',
                    'description': 'Monitor data quality',
                    'condition': lambda ctx: 'missing_data' in ctx,
                    'action': {'type': 'set_alert', 'alert_type': 'data_quality'}
                }
            ]
        }
    
    def generate_recommendations(self, df: pd.DataFrame,
                                 dataset_id: str,
                                 user_id: str = None,
                                 max_recommendations: int = 5) -> List[Recommendation]:
        """
        Generate personalized recommendations.
        
        Returns:
            List of recommendations sorted by relevance
        """
        recommendations = []
        
        # 1. Analyze context
        context_signals = self.context_analyzer.analyze_data_context(df, dataset_id)
        context_dict = {k: v.signal_value for k, v in context_signals.items()}
        
        # 2. Get user profile
        user_profile = None
        if user_id:
            user_profile = self.behavior_tracker.get_user_profile(user_id)
        
        # 3. Generate from templates
        for rec_type, templates in self.recommendation_templates.items():
            for template in templates:
                # Check if condition is met
                if template['condition'](context_dict):
                    confidence = self._calculate_confidence(
                        template, context_dict, user_profile
                    )
                    
                    if confidence > 0.5:  # Minimum confidence threshold
                        rec = Recommendation(
                            recommendation_id=f"rec_{datetime.now().strftime('%Y%m%d%H%M%S')}_{len(recommendations)}",
                            recommendation_type=rec_type,
                            title=template['title'],
                            description=template['description'],
                            confidence=confidence,
                            context=context_dict,
                            action=template['action'],
                            priority=int(confidence * 10),
                            expires_at=datetime.now() + timedelta(hours=24),
                            generated_at=datetime.now(),
                            user_id=user_id
                        )
                        recommendations.append(rec)
        
        # 4. Add personalized recommendations based on user history
        if user_profile and not user_profile.get('is_new_user', True):
            personalized = self._generate_personalized_recommendations(
                user_profile, context_dict, df
            )
            recommendations.extend(personalized)
        
        # 5. Sort by confidence and priority
        recommendations.sort(key=lambda x: (x.confidence, x.priority), reverse=True)
        
        return recommendations[:max_recommendations]
    
    def _calculate_confidence(self, template: Dict,
                             context: Dict,
                             user_profile: Optional[Dict]) -> float:
        """Calculate confidence score for recommendation."""
        base_confidence = 0.6
        
        # Boost based on context match
        if template['action'].get('type') == 'create_chart':
            chart_type = template['action'].get('chart_type')
            
            if chart_type == 'line' and 'has_time_series' in context:
                base_confidence += 0.3
            
            elif chart_type == 'heatmap' and 'multiple_metrics' in context:
                base_confidence += 0.2
        
        # Boost based on user preference
        if user_profile and not user_profile.get('is_new_user', True):
            preferred_charts = [p.value for p in user_profile.get('top_chart_types', [])]
            if template['action'].get('chart_type') in preferred_charts:
                base_confidence += 0.1
        
        return min(base_confidence, 1.0)
    
    def _generate_personalized_recommendations(self, user_profile: Dict,
                                              context: Dict,
                                              df: pd.DataFrame) -> List[Recommendation]:
        """Generate personalized recommendations based on user history."""
        personalized = []
        
        # Recommend based on frequently used metrics
        top_metrics = user_profile.get('top_metrics', [])
        if top_metrics and 'multiple_metrics' in context:
            for metric_pref in top_metrics[:2]:
                metric = metric_pref.value
                if metric in df.columns:
                    rec = Recommendation(
                        recommendation_id=f"rec_personalized_{metric}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        recommendation_type=RecommendationType.METRIC,
                        title=f"Analyze {metric}",
                        description=f"You frequently use {metric}. Explore trends and patterns.",
                        confidence=0.75,
                        context=context,
                        action={'type': 'create_metric_view', 'metric': metric},
                        priority=7,
                        expires_at=datetime.now() + timedelta(hours=12),
                        generated_at=datetime.now(),
                        user_id=user_profile.get('user_id')
                    )
                    personalized.append(rec)
        
        return personalized
    
    def track_recommendation_feedback(self, recommendation_id: str,
                                     user_id: str,
                                     feedback: str,
                                     context: Dict):
        """Track user feedback on recommendation."""
        # Learn from feedback
        if feedback == 'accepted':
            # Boost similar recommendations in future
            pass
        elif feedback == 'rejected':
            # Reduce similar recommendations
            pass
        
        # Track as user action
        self.behavior_tracker.track_action(
            user_id,
            'recommendation_feedback',
            {'recommendation_id': recommendation_id, 'feedback': feedback},
            context
        )
    
    def get_proactive_alerts(self, df: pd.DataFrame,
                            dataset_id: str,
                            user_id: str = None) -> List[Recommendation]:
        """Generate proactive alerts."""
        alerts = []
        
        # Check for data quality issues
        high_null_cols = [c for c in df.columns if df[c].isnull().mean() > 0.3]
        if high_null_cols:
            alert = Recommendation(
                recommendation_id=f"alert_quality_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                recommendation_type=RecommendationType.ALERT,
                title='Data Quality Alert',
                description=f'High missing data detected in: {", ".join(high_null_cols[:3])}',
                confidence=0.9,
                context={'missing_columns': high_null_cols},
                action={'type': 'open_data_quality_view'},
                priority=9,
                expires_at=datetime.now() + timedelta(hours=4),
                generated_at=datetime.now(),
                user_id=user_id
            )
            alerts.append(alert)
        
        # Check for outliers
        for col in df.select_dtypes(include=[np.number]).columns[:3]:
            outliers = df[(df[col] < df[col].quantile(0.01)) | 
                         (df[col] > df[col].quantile(0.99))]
            if len(outliers) > len(df) * 0.05:
                alert = Recommendation(
                    recommendation_id=f"alert_outliers_{col}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    recommendation_type=RecommendationType.ALERT,
                    title=f'Outliers Detected in {col}',
                    description=f'{len(outliers)} outlier values found ({len(outliers)/len(df):.1%})',
                    confidence=0.85,
                    context={'column': col, 'outlier_count': len(outliers)},
                    action={'type': 'view_outliers', 'column': col},
                    priority=7,
                    expires_at=datetime.now() + timedelta(hours=6),
                    generated_at=datetime.now(),
                    user_id=user_id
                )
                alerts.append(alert)
        
        return alerts


# Global instance
recommendation_engine = RecommendationEngine()


# Convenience functions
def get_smart_recommendations(df: pd.DataFrame,
                             dataset_id: str,
                             user_id: str = None) -> List[Recommendation]:
    """Quick function to get recommendations."""
    return recommendation_engine.generate_recommendations(
        df, dataset_id, user_id
    )


def track_user_action(user_id: str, action_type: str,
                     details: Dict, context: Dict):
    """Quick function to track user action."""
    recommendation_engine.behavior_tracker.track_action(
        user_id, action_type, details, context
    )


def get_proactive_alerts(df: pd.DataFrame,
                        dataset_id: str,
                        user_id: str = None) -> List[Recommendation]:
    """Quick function to get proactive alerts."""
    return recommendation_engine.get_proactive_alerts(df, dataset_id, user_id)

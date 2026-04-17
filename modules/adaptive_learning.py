"""
Adaptive Learning Engine Module
Continuous learning from uploaded datasets to make platform smarter over time
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
import json
import pickle
from pathlib import Path


@dataclass
class DataPattern:
    """Detected pattern in data."""
    pattern_id: str
    pattern_type: str  # 'distribution', 'correlation', 'trend', 'seasonality', 'outlier'
    description: str
    confidence: float
    features: List[str]
    statistics: Dict[str, Any]
    first_seen: datetime
    last_seen: datetime
    occurrence_count: int = 1
    datasets: List[str] = field(default_factory=list)


@dataclass
class LearnedInsight:
    """Insight learned from data analysis."""
    insight_id: str
    insight_type: str  # 'metric', 'correlation', 'anomaly', 'recommendation'
    description: str
    source_dataset: str
    confidence: float
    supporting_evidence: List[Dict]
    created_at: datetime
    validated: bool = False
    usage_count: int = 0


@dataclass
class DomainKnowledge:
    """Accumulated domain knowledge."""
    domain: str
    concepts: Dict[str, Dict] = field(default_factory=dict)
    relationships: List[Dict] = field(default_factory=list)
    common_metrics: List[str] = field(default_factory=list)
    typical_dimensions: List[str] = field(default_factory=list)
    learned_at: datetime = field(default_factory=datetime.now)


class PatternRecognitionEngine:
    """Recognize patterns across datasets."""
    
    def __init__(self):
        self.detected_patterns: Dict[str, DataPattern] = {}
        self.pattern_history: List[Dict] = []
        self.feature_patterns: Dict[str, List[DataPattern]] = defaultdict(list)
    
    def analyze_dataset(self, df: pd.DataFrame,
                       dataset_id: str) -> List[DataPattern]:
        """Analyze dataset and extract patterns."""
        patterns = []
        
        # 1. Distribution patterns
        patterns.extend(self._detect_distribution_patterns(df, dataset_id))
        
        # 2. Correlation patterns
        patterns.extend(self._detect_correlation_patterns(df, dataset_id))
        
        # 3. Trend patterns (if datetime columns exist)
        patterns.extend(self._detect_trend_patterns(df, dataset_id))
        
        # 4. Seasonality patterns
        patterns.extend(self._detect_seasonality(df, dataset_id))
        
        # 5. Outlier patterns
        patterns.extend(self._detect_outlier_patterns(df, dataset_id))
        
        # Store patterns
        for pattern in patterns:
            self._store_pattern(pattern)
        
        return patterns
    
    def _detect_distribution_patterns(self, df: pd.DataFrame,
                                     dataset_id: str) -> List[DataPattern]:
        """Detect distribution patterns in numeric columns."""
        patterns = []
        
        for col in df.select_dtypes(include=[np.number]).columns:
            data = df[col].dropna()
            
            if len(data) < 10:
                continue
            
            # Check for normal distribution
            skewness = data.skew()
            kurtosis = data.kurtosis()
            
            if abs(skewness) < 0.5 and abs(kurtosis) < 3:
                pattern = DataPattern(
                    pattern_id=f"dist_normal_{col}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    pattern_type='distribution',
                    description=f"{col} follows approximately normal distribution",
                    confidence=0.8,
                    features=[col],
                    statistics={'skewness': skewness, 'kurtosis': kurtosis},
                    first_seen=datetime.now(),
                    last_seen=datetime.now(),
                    datasets=[dataset_id]
                )
                patterns.append(pattern)
            
            # Check for skewed distribution
            elif abs(skewness) > 2:
                direction = 'right' if skewness > 0 else 'left'
                pattern = DataPattern(
                    pattern_id=f"dist_skewed_{col}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    pattern_type='distribution',
                    description=f"{col} has {direction}-skewed distribution",
                    confidence=0.85,
                    features=[col],
                    statistics={'skewness': skewness},
                    first_seen=datetime.now(),
                    last_seen=datetime.now(),
                    datasets=[dataset_id]
                )
                patterns.append(pattern)
        
        return patterns
    
    def _detect_correlation_patterns(self, df: pd.DataFrame,
                                    dataset_id: str) -> List[DataPattern]:
        """Detect correlation patterns."""
        patterns = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) < 2:
            return patterns
        
        corr_matrix = df[numeric_cols].corr()
        
        for i in range(len(numeric_cols)):
            for j in range(i+1, len(numeric_cols)):
                corr_val = corr_matrix.iloc[i, j]
                
                if abs(corr_val) > 0.7:  # Strong correlation
                    strength = 'strong positive' if corr_val > 0 else 'strong negative'
                    
                    pattern = DataPattern(
                        pattern_id=f"corr_{numeric_cols[i]}_{numeric_cols[j]}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        pattern_type='correlation',
                        description=f"{numeric_cols[i]} and {numeric_cols[j]} have {strength} correlation ({corr_val:.2f})",
                        confidence=abs(corr_val),
                        features=[numeric_cols[i], numeric_cols[j]],
                        statistics={'correlation': corr_val},
                        first_seen=datetime.now(),
                        last_seen=datetime.now(),
                        datasets=[dataset_id]
                    )
                    patterns.append(pattern)
        
        return patterns
    
    def _detect_trend_patterns(self, df: pd.DataFrame,
                              dataset_id: str) -> List[DataPattern]:
        """Detect trend patterns in time series data."""
        patterns = []
        
        # Find datetime columns
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        
        for date_col in datetime_cols:
            for num_col in df.select_dtypes(include=[np.number]).columns:
                # Group by date and calculate trend
                daily_data = df.groupby(df[date_col].dt.date)[num_col].mean()
                
                if len(daily_data) < 5:
                    continue
                
                # Simple linear trend
                x = np.arange(len(daily_data))
                y = daily_data.values
                
                if len(y) > 0 and not np.isnan(y).all():
                    slope = np.polyfit(x, y, 1)[0]
                    
                    if abs(slope) > np.std(y) * 0.1:  # Significant trend
                        direction = 'increasing' if slope > 0 else 'decreasing'
                        
                        pattern = DataPattern(
                            pattern_id=f"trend_{num_col}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                            pattern_type='trend',
                            description=f"{num_col} shows {direction} trend over time",
                            confidence=min(abs(slope) / (np.std(y) + 1e-10), 1.0),
                            features=[num_col, date_col],
                            statistics={'slope': slope, 'std': np.std(y)},
                            first_seen=datetime.now(),
                            last_seen=datetime.now(),
                            datasets=[dataset_id]
                        )
                        patterns.append(pattern)
        
        return patterns
    
    def _detect_seasonality(self, df: pd.DataFrame,
                           dataset_id: str) -> List[DataPattern]:
        """Detect seasonality patterns."""
        patterns = []
        
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        
        for date_col in datetime_cols:
            for num_col in df.select_dtypes(include=[np.number]).columns:
                df_copy = df.copy()
                df_copy['month'] = df_copy[date_col].dt.month
                df_copy['dayofweek'] = df_copy[date_col].dt.dayofweek
                
                # Check monthly seasonality
                monthly_avg = df_copy.groupby('month')[num_col].mean()
                monthly_std = monthly_avg.std()
                monthly_mean = monthly_avg.mean()
                
                if monthly_mean > 0 and monthly_std / monthly_mean > 0.2:
                    pattern = DataPattern(
                        pattern_id=f"seasonal_monthly_{num_col}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        pattern_type='seasonality',
                        description=f"{num_col} shows monthly seasonality",
                        confidence=0.75,
                        features=[num_col, date_col],
                        statistics={'monthly_cv': monthly_std / monthly_mean},
                        first_seen=datetime.now(),
                        last_seen=datetime.now(),
                        datasets=[dataset_id]
                    )
                    patterns.append(pattern)
        
        return patterns
    
    def _detect_outlier_patterns(self, df: pd.DataFrame,
                                dataset_id: str) -> List[DataPattern]:
        """Detect outlier patterns."""
        patterns = []
        
        for col in df.select_dtypes(include=[np.number]).columns:
            data = df[col].dropna()
            
            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1
            
            outliers = data[(data < (Q1 - 1.5 * IQR)) | (data > (Q3 + 1.5 * IQR))]
            outlier_rate = len(outliers) / len(data)
            
            if outlier_rate > 0.05:  # More than 5% outliers
                pattern = DataPattern(
                    pattern_id=f"outliers_{col}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    pattern_type='outlier',
                    description=f"{col} has {outlier_rate:.1%} outliers",
                    confidence=0.9,
                    features=[col],
                    statistics={'outlier_rate': outlier_rate, 'outlier_count': len(outliers)},
                    first_seen=datetime.now(),
                    last_seen=datetime.now(),
                    datasets=[dataset_id]
                )
                patterns.append(pattern)
        
        return patterns
    
    def _store_pattern(self, pattern: DataPattern):
        """Store pattern, merging if similar exists."""
        # Check for similar patterns
        similar_key = None
        for key, existing in self.detected_patterns.items():
            if (existing.pattern_type == pattern.pattern_type and
                set(existing.features) == set(pattern.features)):
                similar_key = key
                break
        
        if similar_key:
            # Update existing pattern
            existing = self.detected_patterns[similar_key]
            existing.occurrence_count += 1
            existing.last_seen = datetime.now()
            if pattern.datasets[0] not in existing.datasets:
                existing.datasets.append(pattern.datasets[0])
            existing.confidence = (existing.confidence + pattern.confidence) / 2
        else:
            # Store new pattern
            self.detected_patterns[pattern.pattern_id] = pattern
    
    def get_common_patterns(self, min_occurrences: int = 2) -> List[DataPattern]:
        """Get patterns seen multiple times."""
        return [
            p for p in self.detected_patterns.values()
            if p.occurrence_count >= min_occurrences
        ]
    
    def suggest_for_new_dataset(self, df: pd.DataFrame) -> List[str]:
        """Suggest what to look for in new dataset based on learned patterns."""
        suggestions = []
        
        common_patterns = self.get_common_patterns(min_occurrences=2)
        
        for pattern in common_patterns:
            # Check if pattern might apply to new dataset
            has_relevant_features = any(
                feat in df.columns or 
                any(similar in df.columns for similar in self._get_similar_features(feat))
                for feat in pattern.features
            )
            
            if has_relevant_features:
                suggestions.append(
                    f"Look for: {pattern.description} (seen {pattern.occurrence_count} times)"
                )
        
        return suggestions
    
    def _get_similar_features(self, feature_name: str) -> List[str]:
        """Get potentially similar feature names."""
        # Simple similarity matching
        similar = []
        common_suffixes = ['_amount', '_total', '_count', '_price', '_revenue', '_cost']
        
        for suffix in common_suffixes:
            if feature_name.endswith(suffix):
                base = feature_name[:-len(suffix)]
                similar.extend([base + s for s in common_suffixes if s != suffix])
        
        return similar


class LearningMemory:
    """Store and retrieve learned knowledge."""
    
    def __init__(self, storage_path: str = "data/learning_memory"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.learned_insights: Dict[str, LearnedInsight] = {}
        self.domain_knowledge: Dict[str, DomainKnowledge] = {}
        self.user_preferences: Dict[str, Dict] = defaultdict(dict)
        
        self._load_memory()
    
    def _load_memory(self):
        """Load saved memory."""
        insights_file = self.storage_path / "insights.json"
        if insights_file.exists():
            with open(insights_file, 'r') as f:
                data = json.load(f)
                for insight_data in data:
                    insight = LearnedInsight(
                        insight_id=insight_data['insight_id'],
                        insight_type=insight_data['insight_type'],
                        description=insight_data['description'],
                        source_dataset=insight_data['source_dataset'],
                        confidence=insight_data['confidence'],
                        supporting_evidence=insight_data['supporting_evidence'],
                        created_at=datetime.fromisoformat(insight_data['created_at']),
                        validated=insight_data.get('validated', False),
                        usage_count=insight_data.get('usage_count', 0)
                    )
                    self.learned_insights[insight.insight_id] = insight
    
    def save_memory(self):
        """Save learned knowledge."""
        insights_data = [
            {
                'insight_id': i.insight_id,
                'insight_type': i.insight_type,
                'description': i.description,
                'source_dataset': i.source_dataset,
                'confidence': i.confidence,
                'supporting_evidence': i.supporting_evidence,
                'created_at': i.created_at.isoformat(),
                'validated': i.validated,
                'usage_count': i.usage_count
            }
            for i in self.learned_insights.values()
        ]
        
        with open(self.storage_path / "insights.json", 'w') as f:
            json.dump(insights_data, f, indent=2)
    
    def store_insight(self, insight: LearnedInsight):
        """Store new insight."""
        self.learned_insights[insight.insight_id] = insight
        self.save_memory()
    
    def get_relevant_insights(self, dataset_context: Dict,
                             min_confidence: float = 0.7) -> List[LearnedInsight]:
        """Get insights relevant to dataset context."""
        relevant = []
        
        for insight in self.learned_insights.values():
            if insight.confidence < min_confidence:
                continue
            
            # Check relevance based on features/columns
            if any(
                col in insight.description or 
                col in str(insight.supporting_evidence)
                for col in dataset_context.get('columns', [])
            ):
                relevant.append(insight)
        
        return sorted(relevant, key=lambda x: x.confidence, reverse=True)
    
    def learn_user_preference(self, user_id: str,
                             preference_type: str,
                             value: Any):
        """Learn user preference."""
        if preference_type not in self.user_preferences[user_id]:
            self.user_preferences[user_id][preference_type] = []
        
        self.user_preferences[user_id][preference_type].append({
            'value': value,
            'timestamp': datetime.now(),
            'count': self.user_preferences[user_id][preference_type].count(value) + 1
        })
    
    def get_user_preference(self, user_id: str,
                           preference_type: str) -> Optional[Any]:
        """Get most common user preference."""
        prefs = self.user_preferences[user_id].get(preference_type, [])
        if not prefs:
            return None
        
        # Return most frequent
        from collections import Counter
        values = [p['value'] for p in prefs]
        most_common = Counter(values).most_common(1)
        
        return most_common[0][0] if most_common else None


class AdaptiveLearningEngine:
    """Main adaptive learning engine."""
    
    def __init__(self):
        self.pattern_engine = PatternRecognitionEngine()
        self.memory = LearningMemory()
        self.learning_stats = {
            'datasets_processed': 0,
            'patterns_learned': 0,
            'insights_generated': 0,
            'learning_start_date': datetime.now()
        }
    
    def process_new_dataset(self, df: pd.DataFrame,
                         dataset_id: str,
                         domain: str = None) -> Dict[str, Any]:
        """
        Process new dataset and learn from it.
        
        Returns:
            Learning results including patterns and insights
        """
        results = {
            'patterns': [],
            'insights': [],
            'suggestions': [],
            'confidence_boost': []
        }
        
        # 1. Detect patterns
        patterns = self.pattern_engine.analyze_dataset(df, dataset_id)
        results['patterns'] = [p.__dict__ for p in patterns]
        self.learning_stats['patterns_learned'] += len(patterns)
        
        # 2. Generate insights
        insights = self._generate_insights(df, dataset_id, patterns)
        for insight in insights:
            self.memory.store_insight(insight)
        results['insights'] = [i.__dict__ for i in insights]
        self.learning_stats['insights_generated'] += len(insights)
        
        # 3. Get suggestions from previous learning
        suggestions = self.pattern_engine.suggest_for_new_dataset(df)
        results['suggestions'] = suggestions
        
        # 4. Boost confidence for known patterns
        confidence_boost = self._boost_confidence(df, dataset_id, patterns)
        results['confidence_boost'] = confidence_boost
        
        self.learning_stats['datasets_processed'] += 1
        
        return results
    
    def _generate_insights(self, df: pd.DataFrame,
                          dataset_id: str,
                          patterns: List[DataPattern]) -> List[LearnedInsight]:
        """Generate insights from patterns."""
        insights = []
        
        for pattern in patterns:
            if pattern.occurrence_count >= 2:
                insight = LearnedInsight(
                    insight_id=f"insight_{pattern.pattern_id}",
                    insight_type=pattern.pattern_type,
                    description=f"Recurring pattern: {pattern.description}",
                    source_dataset=dataset_id,
                    confidence=pattern.confidence,
                    supporting_evidence=[{
                        'pattern_id': pattern.pattern_id,
                        'occurrences': pattern.occurrence_count,
                        'datasets': pattern.datasets
                    }],
                    created_at=datetime.now()
                )
                insights.append(insight)
        
        # Generate additional insights
        if len(df) > 100:
            # Data quality insight
            null_rate = df.isnull().sum().sum() / (len(df) * len(df.columns))
            if null_rate < 0.05:
                insight = LearnedInsight(
                    insight_id=f"quality_{dataset_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    insight_type='quality',
                    description=f"High quality data: only {null_rate:.1%} missing values",
                    source_dataset=dataset_id,
                    confidence=0.9,
                    supporting_evidence=[{'null_rate': null_rate}],
                    created_at=datetime.now()
                )
                insights.append(insight)
        
        return insights
    
    def _boost_confidence(self, df: pd.DataFrame,
                         dataset_id: str,
                         patterns: List[DataPattern]) -> List[str]:
        """Boost confidence for previously seen patterns."""
        boosts = []
        
        for pattern in patterns:
            if pattern.occurrence_count > 2:
                boosts.append(
                    f"Pattern '{pattern.description}' confirmed "
                    f"({pattern.occurrence_count} occurrences, {pattern.confidence:.0%} confidence)"
                )
        
        return boosts
    
    def get_smart_suggestions(self, df: pd.DataFrame,
                             task_type: str = 'analysis') -> List[Dict]:
        """Get smart suggestions based on learned patterns."""
        suggestions = []
        
        # Suggest visualizations
        if task_type == 'analysis':
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
            datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
            
            if datetime_cols and numeric_cols:
                suggestions.append({
                    'type': 'visualization',
                    'suggestion': f"Create time series chart: {numeric_cols[0]} over {datetime_cols[0]}",
                    'reason': 'Time series data detected',
                    'priority': 'high'
                })
            
            if len(numeric_cols) >= 2:
                suggestions.append({
                    'type': 'visualization',
                    'suggestion': f"Explore correlation between {numeric_cols[0]} and {numeric_cols[1]}",
                    'reason': 'Multiple numeric columns available',
                    'priority': 'medium'
                })
            
            if categorical_cols and numeric_cols:
                suggestions.append({
                    'type': 'visualization',
                    'suggestion': f"Compare {numeric_cols[0]} by {categorical_cols[0]}",
                    'reason': 'Good for categorical breakdown',
                    'priority': 'medium'
                })
        
        # Add suggestions from learned patterns
        pattern_suggestions = self.pattern_engine.suggest_for_new_dataset(df)
        for sugg in pattern_suggestions[:3]:
            suggestions.append({
                'type': 'pattern_based',
                'suggestion': sugg,
                'reason': 'Based on patterns from previous datasets',
                'priority': 'high'
            })
        
        return suggestions
    
    def get_learning_progress(self) -> Dict[str, Any]:
        """Get learning progress statistics."""
        return {
            **self.learning_stats,
            'days_learning': (datetime.now() - self.learning_stats['learning_start_date']).days,
            'patterns_in_memory': len(self.pattern_engine.detected_patterns),
            'insights_in_memory': len(self.memory.learned_insights),
            'unique_datasets_seen': len(set(
                ds for p in self.pattern_engine.detected_patterns.values() 
                for ds in p.datasets
            ))
        }
    
    def export_learned_knowledge(self) -> Dict[str, Any]:
        """Export all learned knowledge."""
        return {
            'patterns': [
                {
                    'pattern_id': p.pattern_id,
                    'pattern_type': p.pattern_type,
                    'description': p.description,
                    'confidence': p.confidence,
                    'occurrence_count': p.occurrence_count,
                    'features': p.features,
                    'datasets': p.datasets
                }
                for p in self.pattern_engine.detected_patterns.values()
            ],
            'insights': [
                {
                    'insight_id': i.insight_id,
                    'insight_type': i.insight_type,
                    'description': i.description,
                    'confidence': i.confidence,
                    'validated': i.validated,
                    'usage_count': i.usage_count
                }
                for i in self.memory.learned_insights.values()
            ],
            'stats': self.learning_stats
        }


# Global instance
adaptive_learning = AdaptiveLearningEngine()


# Convenience functions
def learn_from_dataset(df: pd.DataFrame, dataset_id: str,
                      domain: str = None) -> Dict:
    """Quick function to learn from dataset."""
    return adaptive_learning.process_new_dataset(df, dataset_id, domain)


def get_smart_suggestions(df: pd.DataFrame) -> List[Dict]:
    """Quick function to get suggestions."""
    return adaptive_learning.get_smart_suggestions(df)


def get_learning_stats() -> Dict:
    """Quick function to get learning statistics."""
    return adaptive_learning.get_learning_progress()

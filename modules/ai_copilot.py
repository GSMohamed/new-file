"""
AI Co-Pilot for Data Analysis Module
Smart visualization suggestions, anomaly detection, and natural language insights
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from collections import defaultdict


class InsightType(Enum):
    """Types of insights."""
    TREND = "trend"
    ANOMALY = "anomaly"
    CORRELATION = "correlation"
    DISTRIBUTION = "distribution"
    COMPARISON = "comparison"
    PREDICTION = "prediction"
    SEGMENTATION = "segmentation"


@dataclass
class DataInsight:
    """Generated data insight."""
    insight_id: str
    insight_type: InsightType
    title: str
    description: str
    confidence: float
    supporting_data: Dict[str, Any]
    visualization_suggestion: Optional[str]
    action_items: List[str]
    generated_at: datetime


@dataclass
class ChartSuggestion:
    """Suggested chart configuration."""
    suggestion_id: str
    chart_type: str
    title: str
    x_column: Optional[str]
    y_column: Optional[str]
    color_column: Optional[str]
    reason: str
    suitability_score: float
    estimated_insight_value: int  # 1-10


class SmartVisualizationSuggester:
    """Suggest best visualizations for data."""
    
    def __init__(self):
        self.chart_rules = {
            'line': {
                'conditions': ['time_series', 'trend_analysis', 'sequential'],
                'required_types': ['datetime', 'numeric'],
                'score_boost': 0.3
            },
            'bar': {
                'conditions': ['categorical_comparison', 'ranking'],
                'required_types': ['categorical', 'numeric'],
                'score_boost': 0.2
            },
            'scatter': {
                'conditions': ['correlation', 'distribution', 'relationship'],
                'required_types': ['numeric', 'numeric'],
                'score_boost': 0.25
            },
            'pie': {
                'conditions': ['proportion', 'composition', 'part_to_whole'],
                'required_types': ['categorical', 'numeric'],
                'score_boost': 0.15
            },
            'heatmap': {
                'conditions': ['correlation_matrix', 'density', 'comparison'],
                'required_types': ['numeric_multiple'],
                'score_boost': 0.2
            },
            'histogram': {
                'conditions': ['distribution', 'frequency'],
                'required_types': ['numeric'],
                'score_boost': 0.15
            },
            'box': {
                'conditions': ['outliers', 'distribution_comparison', 'statistics'],
                'required_types': ['categorical', 'numeric'],
                'score_boost': 0.15
            },
            'area': {
                'conditions': ['cumulative', 'volume', 'trend'],
                'required_types': ['datetime', 'numeric'],
                'score_boost': 0.15
            }
        }
    
    def suggest_charts(self, df: pd.DataFrame,
                      max_suggestions: int = 5) -> List[ChartSuggestion]:
        """Suggest best charts for the data."""
        suggestions = []
        
        # Analyze data characteristics
        data_profile = self._analyze_data_profile(df)
        
        # Score each chart type
        for chart_type, rules in self.chart_rules.items():
            score, reason = self._score_chart_type(chart_type, data_profile, df)
            
            if score > 0.5:  # Minimum threshold
                # Find best column combinations
                columns_config = self._find_best_columns(chart_type, df)
                
                if columns_config:
                    suggestion = ChartSuggestion(
                        suggestion_id=f"chart_{chart_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        chart_type=chart_type,
                        title=columns_config.get('title', f'{chart_type.title()} Chart'),
                        x_column=columns_config.get('x'),
                        y_column=columns_config.get('y'),
                        color_column=columns_config.get('color'),
                        reason=reason,
                        suitability_score=score,
                        estimated_insight_value=int(score * 10)
                    )
                    suggestions.append(suggestion)
        
        # Sort by score
        suggestions.sort(key=lambda x: x.suitability_score, reverse=True)
        
        return suggestions[:max_suggestions]
    
    def _analyze_data_profile(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data characteristics."""
        profile = {
            'has_datetime': len(df.select_dtypes(include=['datetime64']).columns) > 0,
            'numeric_count': len(df.select_dtypes(include=[np.number]).columns),
            'categorical_count': len(df.select_dtypes(include=['object', 'category']).columns),
            'row_count': len(df),
            'time_series_potential': False,
            'high_cardinality_columns': []
        }
        
        # Check for time series potential
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        if len(datetime_cols) > 0:
            profile['time_series_potential'] = True
            profile['datetime_column'] = datetime_cols[0]
        
        # Find high cardinality columns
        for col in df.select_dtypes(include=['object']).columns:
            if df[col].nunique() > 50:
                profile['high_cardinality_columns'].append(col)
        
        return profile
    
    def _score_chart_type(self, chart_type: str,
                         data_profile: Dict,
                         df: pd.DataFrame) -> Tuple[float, str]:
        """Score suitability of chart type."""
        rules = self.chart_rules[chart_type]
        score = 0.5  # Base score
        reasons = []
        
        # Check conditions
        if 'time_series' in rules['conditions'] and data_profile['time_series_potential']:
            score += rules['score_boost']
            reasons.append("Time series data detected")
        
        if 'categorical_comparison' in rules['conditions'] and data_profile['categorical_count'] > 0:
            score += rules['score_boost']
            reasons.append("Good for categorical comparison")
        
        if 'numeric_multiple' in rules['required_types'] and data_profile['numeric_count'] >= 3:
            score += rules['score_boost']
            reasons.append("Multiple numeric columns available")
        
        if 'distribution' in rules['conditions'] and data_profile['numeric_count'] > 0:
            score += rules['score_boost'] * 0.5
            reasons.append("Can show distribution")
        
        return min(score, 1.0), "; ".join(reasons) if reasons else "General suitability"
    
    def _find_best_columns(self, chart_type: str,
                          df: pd.DataFrame) -> Optional[Dict]:
        """Find best column combination for chart type."""
        datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        if chart_type == 'line':
            if datetime_cols and numeric_cols:
                return {
                    'x': datetime_cols[0],
                    'y': numeric_cols[0],
                    'title': f'{numeric_cols[0]} Over Time'
                }
        
        elif chart_type == 'bar':
            if categorical_cols and numeric_cols:
                return {
                    'x': categorical_cols[0],
                    'y': numeric_cols[0],
                    'title': f'{numeric_cols[0]} by {categorical_cols[0]}'
                }
        
        elif chart_type == 'scatter':
            if len(numeric_cols) >= 2:
                return {
                    'x': numeric_cols[0],
                    'y': numeric_cols[1],
                    'color': categorical_cols[0] if categorical_cols else None,
                    'title': f'{numeric_cols[0]} vs {numeric_cols[1]}'
                }
        
        elif chart_type == 'pie':
            if categorical_cols:
                return {
                    'x': categorical_cols[0],
                    'title': f'Distribution of {categorical_cols[0]}'
                }
        
        elif chart_type == 'histogram':
            if numeric_cols:
                return {
                    'x': numeric_cols[0],
                    'title': f'Distribution of {numeric_cols[0]}'
                }
        
        elif chart_type == 'heatmap':
            if len(numeric_cols) >= 2:
                return {
                    'title': 'Correlation Heatmap'
                }
        
        elif chart_type == 'box':
            if categorical_cols and numeric_cols:
                return {
                    'x': categorical_cols[0],
                    'y': numeric_cols[0],
                    'title': f'{numeric_cols[0]} Distribution by {categorical_cols[0]}'
                }
        
        return None


class AnomalyDetectionEngine:
    """Detect anomalies and unusual patterns."""
    
    def __init__(self):
        self.detected_anomalies: List[Dict] = []
        self.baseline_stats: Dict[str, Dict] = {}
    
    def detect_anomalies(self, df: pd.DataFrame,
                        dataset_id: str) -> List[DataInsight]:
        """Detect anomalies in data."""
        insights = []
        
        # 1. Statistical outliers
        insights.extend(self._detect_statistical_outliers(df, dataset_id))
        
        # 2. Distribution shifts
        insights.extend(self._detect_distribution_shifts(df, dataset_id))
        
        # 3. Missing data patterns
        insights.extend(self._detect_missing_data_patterns(df, dataset_id))
        
        # 4. Correlation breaks
        insights.extend(self._detect_correlation_breaks(df, dataset_id))
        
        return insights
    
    def _detect_statistical_outliers(self, df: pd.DataFrame,
                                     dataset_id: str) -> List[DataInsight]:
        """Detect statistical outliers using IQR method."""
        insights = []
        
        for col in df.select_dtypes(include=[np.number]).columns:
            data = df[col].dropna()
            
            if len(data) < 10:
                continue
            
            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1
            
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = data[(data < lower_bound) | (data > upper_bound)]
            outlier_rate = len(outliers) / len(data)
            
            if outlier_rate > 0.02:  # More than 2% outliers
                insight = DataInsight(
                    insight_id=f"anomaly_outliers_{col}_{dataset_id}",
                    insight_type=InsightType.ANOMALY,
                    title=f"Outliers Detected in {col}",
                    description=f"Found {len(outliers)} outlier values ({outlier_rate:.1%} of data) in {col}. "
                               f"Values outside range: {lower_bound:.2f} to {upper_bound:.2f}",
                    confidence=min(outlier_rate * 5, 0.95),  # Scale confidence
                    supporting_data={
                        'column': col,
                        'outlier_count': len(outliers),
                        'outlier_rate': outlier_rate,
                        'bounds': {'lower': lower_bound, 'upper': upper_bound},
                        'extreme_values': outliers.nsmallest(3).tolist() + outliers.nlargest(3).tolist()
                    },
                    visualization_suggestion='box',
                    action_items=[
                        f"Review {col} for data entry errors",
                        "Consider log transformation if outliers are valid",
                        "Investigate extreme values for business significance"
                    ],
                    generated_at=datetime.now()
                )
                insights.append(insight)
        
        return insights
    
    def _detect_distribution_shifts(self, df: pd.DataFrame,
                                   dataset_id: str) -> List[DataInsight]:
        """Detect if distribution differs from expected."""
        insights = []
        
        for col in df.select_dtypes(include=[np.number]).columns:
            data = df[col].dropna()
            
            if len(data) < 30:
                continue
            
            skewness = data.skew()
            
            if abs(skewness) > 2:
                direction = "highly right-skewed" if skewness > 0 else "highly left-skewed"
                
                insight = DataInsight(
                    insight_id=f"anomaly_skew_{col}_{dataset_id}",
                    insight_type=InsightType.DISTRIBUTION,
                    title=f"Unusual Distribution in {col}",
                    description=f"{col} shows {direction} distribution (skewness: {skewness:.2f}). "
                               "This may indicate outliers or need for transformation.",
                    confidence=min(abs(skewness) / 3, 0.9),
                    supporting_data={
                        'column': col,
                        'skewness': skewness,
                        'mean': data.mean(),
                        'median': data.median()
                    },
                    visualization_suggestion='histogram',
                    action_items=[
                        "Consider data transformation (log, sqrt)",
                        "Check for data collection issues",
                        "Use median instead of mean for central tendency"
                    ],
                    generated_at=datetime.now()
                )
                insights.append(insight)
        
        return insights
    
    def _detect_missing_data_patterns(self, df: pd.DataFrame,
                                    dataset_id: str) -> List[DataInsight]:
        """Detect unusual missing data patterns."""
        insights = []
        
        null_rates = df.isnull().mean()
        high_null_cols = null_rates[null_rates > 0.1].index.tolist()
        
        if high_null_cols:
            insight = DataInsight(
                insight_id=f"anomaly_missing_{dataset_id}",
                insight_type=InsightType.ANOMALY,
                title="Significant Missing Data Detected",
                description=f"Found {len(high_null_cols)} columns with >10% missing values: "
                           f"{', '.join(high_null_cols[:3])}",
                confidence=0.8,
                supporting_data={
                    'columns': high_null_cols,
                    'null_rates': null_rates[high_null_cols].to_dict()
                },
                visualization_suggestion='heatmap',
                action_items=[
                    "Impute missing values or remove incomplete rows",
                    "Investigate data collection process",
                    "Consider using only complete cases for analysis"
                ],
                generated_at=datetime.now()
            )
            insights.append(insight)
        
        return insights
    
    def _detect_correlation_breaks(self, df: pd.DataFrame,
                                 dataset_id: str) -> List[DataInsight]:
        """Detect unexpected correlations or lack thereof."""
        insights = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) < 2:
            return insights
        
        corr_matrix = df[numeric_cols].corr()
        
        # Find strong correlations
        for i in range(len(numeric_cols)):
            for j in range(i+1, len(numeric_cols)):
                corr_val = corr_matrix.iloc[i, j]
                
                if abs(corr_val) > 0.8:  # Strong correlation
                    insight = DataInsight(
                        insight_id=f"correlation_{numeric_cols[i]}_{numeric_cols[j]}_{dataset_id}",
                        insight_type=InsightType.CORRELATION,
                        title=f"Strong Correlation: {numeric_cols[i]} & {numeric_cols[j]}",
                        description=f"Found {'positive' if corr_val > 0 else 'negative'} correlation "
                                   f"of {abs(corr_val):.2f} between {numeric_cols[i]} and {numeric_cols[j]}",
                        confidence=abs(corr_val),
                        supporting_data={
                            'columns': [numeric_cols[i], numeric_cols[j]],
                            'correlation': corr_val
                        },
                        visualization_suggestion='scatter',
                        action_items=[
                            "Investigate causal relationship",
                            "Consider multicollinearity in models",
                            "Create derived metrics if appropriate"
                        ],
                        generated_at=datetime.now()
                    )
                    insights.append(insight)
        
        return insights


class NaturalLanguageInsightGenerator:
    """Generate insights in natural language."""
    
    def __init__(self):
        self.insight_templates = {
            'trend_increasing': "{metric} is trending upward with {rate}% growth",
            'trend_decreasing': "{metric} is declining by {rate}%",
            'high_performer': "{category} leads with {value} {metric}",
            'outlier_detected': "Unusual {metric} value of {value} detected in {context}",
            'seasonal_pattern': "{metric} shows {season} seasonal pattern",
            'correlation_found': "Strong relationship between {var1} and {var2}"
        }
    
    def generate_narrative(self, df: pd.DataFrame,
                         insights: List[DataInsight]) -> str:
        """Generate narrative summary of data."""
        narrative_parts = []
        
        # Overview
        row_count = len(df)
        col_count = len(df.columns)
        narrative_parts.append(
            f"This dataset contains {row_count:,} records with {col_count} columns."
        )
        
        # Data quality
        null_rate = df.isnull().sum().sum() / (row_count * col_count)
        if null_rate < 0.01:
            narrative_parts.append("The data quality is excellent with minimal missing values.")
        elif null_rate > 0.1:
            narrative_parts.append(f"Note: {null_rate:.1%} of values are missing.")
        
        # Key insights
        if insights:
            narrative_parts.append("\nKey Findings:")
            for i, insight in enumerate(insights[:3], 1):
                narrative_parts.append(f"{i}. {insight.description}")
        
        # Suggestions
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) >= 2:
            narrative_parts.append(
                f"\nRecommended: Explore correlations between {numeric_cols[0]} and {numeric_cols[1]}."
            )
        
        return "\n".join(narrative_parts)
    
    def explain_chart(self, chart_type: str,
                     df: pd.DataFrame,
                     x_col: str,
                     y_col: str) -> str:
        """Generate explanation for a chart."""
        if chart_type == 'line':
            return f"This line chart shows how {y_col} changes over {x_col}. " \
                   f"Look for trends, seasonality, or sudden changes."
        
        elif chart_type == 'bar':
            top_value = df.groupby(x_col)[y_col].sum().nlargest(1)
            return f"This bar chart compares {y_col} across different {x_col} values. " \
                   f"{top_value.index[0]} has the highest value at {top_value.iloc[0]:,.0f}."
        
        elif chart_type == 'scatter':
            corr = df[[x_col, y_col]].corr().iloc[0, 1]
            relationship = "positive" if corr > 0 else "negative"
            strength = "strong" if abs(corr) > 0.7 else "moderate" if abs(corr) > 0.4 else "weak"
            return f"This scatter plot shows a {strength} {relationship} relationship " \
                   f"(correlation: {corr:.2f}) between {x_col} and {y_col}."
        
        return f"Chart showing {y_col} by {x_col}"


class AICoPilot:
    """Main AI Co-Pilot interface."""
    
    def __init__(self):
        self.visualization_suggester = SmartVisualizationSuggester()
        self.anomaly_detector = AnomalyDetectionEngine()
        self.narrative_generator = NaturalLanguageInsightGenerator()
        self.interaction_history: List[Dict] = []
    
    def analyze_data(self, df: pd.DataFrame,
                    dataset_id: str) -> Dict[str, Any]:
        """Complete data analysis with AI assistance."""
        results = {
            'visualization_suggestions': [],
            'insights': [],
            'narrative': '',
            'recommended_actions': []
        }
        
        # 1. Suggest visualizations
        results['visualization_suggestions'] = self.visualization_suggester.suggest_charts(df)
        
        # 2. Detect anomalies and insights
        results['insights'] = self.anomaly_detector.detect_anomalies(df, dataset_id)
        
        # 3. Generate narrative
        results['narrative'] = self.narrative_generator.generate_narrative(df, results['insights'])
        
        # 4. Compile recommended actions
        for insight in results['insights']:
            results['recommended_actions'].extend(insight.action_items)
        
        return results
    
    def suggest_next_steps(self, current_analysis: Dict,
                          df: pd.DataFrame) -> List[str]:
        """Suggest next analysis steps."""
        suggestions = []
        
        # Based on current visualizations
        if current_analysis.get('visualization_suggestions'):
            top_chart = current_analysis['visualization_suggestions'][0]
            suggestions.append(f"Create a {top_chart.chart_type} chart to explore {top_chart.reason}")
        
        # Based on detected insights
        insights = current_analysis.get('insights', [])
        if any(i.insight_type == InsightType.ANOMALY for i in insights):
            suggestions.append("Investigate detected anomalies for data quality issues")
        
        if any(i.insight_type == InsightType.CORRELATION for i in insights):
            suggestions.append("Build a predictive model using correlated variables")
        
        # General suggestions
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) >= 3:
            suggestions.append("Perform multivariate analysis with dimensionality reduction")
        
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        if len(datetime_cols) > 0:
            suggestions.append("Create time-based aggregations (daily, weekly, monthly)")
        
        return suggestions
    
    def answer_question(self, question: str,
                       df: pd.DataFrame) -> str:
        """Answer natural language question about data."""
        question_lower = question.lower()
        
        # Pattern matching for common questions
        if any(word in question_lower for word in ['how many', 'count', 'total rows']):
            return f"The dataset contains {len(df):,} rows."
        
        elif any(word in question_lower for word in ['columns', 'fields', 'attributes']):
            return f"There are {len(df.columns)} columns: {', '.join(df.columns[:5])}..."
        
        elif any(word in question_lower for word in ['missing', 'null', 'empty']):
            total_missing = df.isnull().sum().sum()
            return f"There are {total_missing:,} missing values ({total_missing/(len(df)*len(df.columns)):.1%} of all data)."
        
        elif any(word in question_lower for word in ['highest', 'maximum', 'max']):
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if numeric_cols.any():
                col = numeric_cols[0]
                max_val = df[col].max()
                return f"The maximum value in {col} is {max_val:,.2f}."
        
        elif any(word in question_lower for word in ['average', 'mean']):
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if numeric_cols.any():
                col = numeric_cols[0]
                mean_val = df[col].mean()
                return f"The average of {col} is {mean_val:,.2f}."
        
        return "I can help you explore this dataset. Try asking about specific columns, trends, or patterns."


# Global instance
ai_copilot = AICoPilot()


# Convenience functions
def analyze_with_copilot(df: pd.DataFrame,
                         dataset_id: str) -> Dict:
    """Quick function for AI analysis."""
    return ai_copilot.analyze_data(df, dataset_id)


def get_chart_suggestions(df: pd.DataFrame) -> List[ChartSuggestion]:
    """Quick function to get chart suggestions."""
    return ai_copilot.visualization_suggester.suggest_charts(df)


def detect_data_anomalies(df: pd.DataFrame,
                         dataset_id: str) -> List[DataInsight]:
    """Quick function to detect anomalies."""
    return ai_copilot.anomaly_detector.detect_anomalies(df, dataset_id)


def ask_data_question(question: str,
                    df: pd.DataFrame) -> str:
    """Quick function to ask question about data."""
    return ai_copilot.answer_question(question, df)

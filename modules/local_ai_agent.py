"""
Local AI Agent Module
Provides rule-based insights and recommendations without external AI APIs
Uses statistical analysis, pattern detection, and business rules
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import Counter
import re


@dataclass
class Insight:
    """Insight data structure."""
    type: str
    title: str
    description: str
    confidence: float
    severity: str  # 'info', 'warning', 'critical'
    category: str
    recommendation: str
    data_points: Optional[Dict] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "title": self.title,
            "description": self.description,
            "confidence": self.confidence,
            "severity": self.severity,
            "category": self.category,
            "recommendation": self.recommendation,
            "data_points": self.data_points,
            "timestamp": self.timestamp.isoformat()
        }


class PatternDetector:
    """Detect patterns in data using statistical methods."""
    
    @staticmethod
    def detect_trends(series: pd.Series) -> Dict[str, Any]:
        """Detect upward or downward trends in time series data."""
        if len(series) < 3:
            return {"trend": "insufficient_data"}
        
        # Simple linear regression
        x = np.arange(len(series))
        y = series.values
        
        # Calculate slope
        n = len(x)
        slope = (n * np.sum(x * y) - np.sum(x) * np.sum(y)) / (n * np.sum(x**2) - np.sum(x)**2)
        
        # Calculate correlation
        correlation = np.corrcoef(x, y)[0, 1] if np.std(x) > 0 and np.std(y) > 0 else 0
        
        trend_strength = abs(correlation)
        
        if trend_strength < 0.3:
            trend = "stable"
        elif slope > 0:
            trend = "increasing"
        else:
            trend = "decreasing"
        
        return {
            "trend": trend,
            "slope": slope,
            "correlation": correlation,
            "strength": trend_strength,
            "percent_change": ((series.iloc[-1] - series.iloc[0]) / series.iloc[0] * 100) if series.iloc[0] != 0 else 0
        }
    
    @staticmethod
    def detect_seasonality(series: pd.Series, date_index: pd.DatetimeIndex) -> Dict[str, Any]:
        """Detect seasonal patterns in time series."""
        if len(series) < 30:
            return {"has_seasonality": False}
        
        # Group by different time periods
        daily_avg = series.groupby(date_index.dayofweek).mean()
        monthly_avg = series.groupby(date_index.month).mean()
        
        # Check for weekly seasonality
        daily_variance = daily_avg.var()
        overall_variance = series.var()
        
        weekly_seasonality = daily_variance > (overall_variance * 0.1)
        
        # Check for monthly seasonality
        monthly_variance = monthly_avg.var()
        monthly_seasonality = monthly_variance > (overall_variance * 0.1)
        
        # Find peak day/month
        peak_day = daily_avg.idxmax() if weekly_seasonality else None
        peak_month = monthly_avg.idxmax() if monthly_seasonality else None
        
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        
        return {
            "has_seasonality": weekly_seasonality or monthly_seasonality,
            "weekly_seasonality": weekly_seasonality,
            "monthly_seasonality": monthly_seasonality,
            "peak_day": days[peak_day] if peak_day is not None else None,
            "peak_month": months[peak_month - 1] if peak_month is not None else None,
            "daily_variance": daily_variance,
            "monthly_variance": monthly_variance
        }
    
    @staticmethod
    def detect_outliers(series: pd.Series, method: str = 'iqr') -> Dict[str, Any]:
        """Detect outliers in a series."""
        if method == 'iqr':
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = series[(series < lower_bound) | (series > upper_bound)]
            
        elif method == 'zscore':
            z_scores = np.abs((series - series.mean()) / series.std())
            outliers = series[z_scores > 3]
            
        else:
            outliers = pd.Series()
        
        outlier_count = len(outliers)
        total_count = len(series)
        outlier_percentage = (outlier_count / total_count) * 100
        
        return {
            "outlier_count": outlier_count,
            "outlier_percentage": outlier_percentage,
            "has_significant_outliers": outlier_percentage > 1,
            "min_outlier": outliers.min() if len(outliers) > 0 else None,
            "max_outlier": outliers.max() if len(outliers) > 0 else None,
            "outlier_indices": outliers.index.tolist()[:10]  # Top 10
        }
    
    @staticmethod
    def detect_distribution_skew(series: pd.Series) -> Dict[str, Any]:
        """Analyze distribution characteristics."""
        from scipy import stats
        
        skewness = stats.skew(series.dropna())
        kurtosis = stats.kurtosis(series.dropna())
        
        if abs(skewness) < 0.5:
            distribution = "approximately_normal"
        elif skewness > 0:
            distribution = "right_skewed"
        else:
            distribution = "left_skewed"
        
        return {
            "distribution": distribution,
            "skewness": skewness,
            "kurtosis": kurtosis,
            "is_normal": abs(skewness) < 0.5 and abs(kurtosis) < 3,
            "mean": series.mean(),
            "median": series.median(),
            "mode": series.mode().iloc[0] if len(series.mode()) > 0 else None
        }


class BusinessRuleEngine:
    """Apply business rules to generate insights."""
    
    # Thresholds for common business metrics
    THRESHOLDS = {
        'conversion_rate': {'low': 0.01, 'medium': 0.03, 'high': 0.05},
        'churn_rate': {'low': 0.02, 'medium': 0.05, 'high': 0.10},
        'retention_rate': {'low': 0.80, 'medium': 0.90, 'high': 0.95},
        'growth_rate': {'low': 0.05, 'medium': 0.10, 'high': 0.20},
        'profit_margin': {'low': 0.10, 'medium': 0.20, 'high': 0.30}
    }
    
    @staticmethod
    def evaluate_kpi(kpi_name: str, value: float, context: str = '') -> Dict[str, Any]:
        """Evaluate a KPI against business thresholds."""
        thresholds = BusinessRuleEngine.THRESHOLDS.get(kpi_name, {})
        
        if not thresholds:
            return {"status": "unknown", "evaluation": "No thresholds defined"}
        
        if value >= thresholds.get('high', 0):
            status = "excellent"
            severity = "info"
        elif value >= thresholds.get('medium', 0):
            status = "good"
            severity = "info"
        elif value >= thresholds.get('low', 0):
            status = "needs_improvement"
            severity = "warning"
        else:
            status = "critical"
            severity = "critical"
        
        recommendations = {
            'conversion_rate': {
                'needs_improvement': 'Review and optimize your conversion funnel',
                'critical': 'Urgent: Major conversion issues detected - investigate immediately'
            },
            'churn_rate': {
                'needs_improvement': 'Implement retention strategies',
                'critical': 'Urgent: High churn rate - immediate action required'
            },
            'retention_rate': {
                'needs_improvement': 'Focus on customer engagement programs',
                'critical': 'Urgent: Retention crisis - address customer satisfaction'
            }
        }
        
        recommendation = recommendations.get(kpi_name, {}).get(status, 'Monitor and track this metric')
        
        return {
            "kpi": kpi_name,
            "value": value,
            "status": status,
            "severity": severity,
            "thresholds": thresholds,
            "recommendation": recommendation
        }
    
    @staticmethod
    def segment_analysis(df: pd.DataFrame, segment_col: str, 
                        metric_col: str) -> Dict[str, Any]:
        """Analyze performance across different segments."""
        segments = df.groupby(segment_col)[metric_col].agg(['sum', 'mean', 'count'])
        segments = segments.sort_values('sum', ascending=False)
        
        total = segments['sum'].sum()
        segments['percentage'] = (segments['sum'] / total * 100).round(2)
        
        # Pareto analysis (80/20 rule)
        segments['cumulative_percentage'] = segments['percentage'].cumsum()
        pareto_point = segments[segments['cumulative_percentage'] <= 80].index
        
        top_segment = segments.index[0]
        bottom_segment = segments.index[-1]
        
        return {
            "segment_count": len(segments),
            "top_performer": {
                "name": top_segment,
                "value": segments.loc[top_segment, 'sum'],
                "percentage": segments.loc[top_segment, 'percentage']
            },
            "bottom_performer": {
                "name": bottom_segment,
                "value": segments.loc[bottom_segment, 'sum'],
                "percentage": segments.loc[bottom_segment, 'percentage']
            },
            "pareto_segments": len(pareto_point),
            "pareto_contribution": segments.loc[pareto_point, 'percentage'].sum(),
            "segment_details": segments.to_dict()
        }


class LocalAIAgent:
    """Main AI agent that generates insights without external APIs."""
    
    def __init__(self):
        self.pattern_detector = PatternDetector()
        self.rule_engine = BusinessRuleEngine()
        self.insights_cache = {}
    
    def analyze_dataset(self, df: pd.DataFrame, 
                       dataset_name: str = "dataset") -> List[Insight]:
        """
        Comprehensive analysis of a dataset to generate insights.
        
        Returns:
            List of Insight objects
        """
        insights = []
        
        # 1. Data Quality Insights
        quality_insights = self._analyze_data_quality(df)
        insights.extend(quality_insights)
        
        # 2. Statistical Insights
        stat_insights = self._analyze_statistics(df)
        insights.extend(stat_insights)
        
        # 3. Correlation Insights
        corr_insights = self._analyze_correlations(df)
        insights.extend(corr_insights)
        
        # 4. Time Series Insights (if datetime columns exist)
        time_insights = self._analyze_time_series(df)
        insights.extend(time_insights)
        
        # 5. Categorical Insights
        cat_insights = self._analyze_categorical(df)
        insights.extend(cat_insights)
        
        # 6. Anomaly Insights
        anomaly_insights = self._detect_anomalies(df)
        insights.extend(anomaly_insights)
        
        # Cache insights
        self.insights_cache[dataset_name] = insights
        
        return insights
    
    def _analyze_data_quality(self, df: pd.DataFrame) -> List[Insight]:
        """Analyze data quality issues."""
        insights = []
        
        # Missing values
        missing_pct = (df.isnull().sum() / len(df) * 100)
        cols_with_missing = missing_pct[missing_pct > 0]
        
        if len(cols_with_missing) > 0:
            worst_col = cols_with_missing.idxmax()
            worst_pct = cols_with_missing.max()
            
            if worst_pct > 20:
                severity = "critical"
            elif worst_pct > 5:
                severity = "warning"
            else:
                severity = "info"
            
            insights.append(Insight(
                type="data_quality",
                title="Missing Values Detected",
                description=f"{len(cols_with_missing)} columns have missing values. "
                          f"'{worst_col}' has the highest missing rate at {worst_pct:.1f}%.",
                confidence=min(0.99, 0.9 + worst_pct/100),
                severity=severity,
                category="data_quality",
                recommendation="Consider imputation strategies or data collection improvements",
                data_points={
                    "columns_affected": len(cols_with_missing),
                    "worst_column": worst_col,
                    "worst_percentage": worst_pct
                }
            ))
        
        # Duplicate rows
        duplicates = df.duplicated().sum()
        if duplicates > 0:
            dup_pct = duplicates / len(df) * 100
            
            insights.append(Insight(
                type="data_quality",
                title="Duplicate Records Found",
                description=f"{duplicates:,} duplicate rows found ({dup_pct:.1f}% of data).",
                confidence=0.99,
                severity="warning" if dup_pct > 5 else "info",
                category="data_quality",
                recommendation="Remove duplicates to avoid analysis bias",
                data_points={"duplicate_count": duplicates, "percentage": dup_pct}
            ))
        
        return insights
    
    def _analyze_statistics(self, df: pd.DataFrame) -> List[Insight]:
        """Generate statistical insights."""
        insights = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols[:5]:  # Analyze first 5 numeric columns
            series = df[col].dropna()
            
            if len(series) < 10:
                continue
            
            # Distribution analysis
            dist_info = self.pattern_detector.detect_distribution_skew(series)
            
            if not dist_info['is_normal']:
                insights.append(Insight(
                    type="distribution",
                    title=f"Non-Normal Distribution in '{col}'",
                    description=f"The column '{col}' shows {dist_info['distribution'].replace('_', ' ')} "
                              f"(skewness: {dist_info['skewness']:.2f}). "
                              f"Mean ({dist_info['mean']:.2f}) differs from median ({dist_info['median']:.2f}).",
                    confidence=0.85,
                    severity="info",
                    category="statistics",
                    recommendation="Consider log transformation or non-parametric methods for analysis",
                    data_points=dist_info
                ))
        
        return insights
    
    def _analyze_correlations(self, df: pd.DataFrame) -> List[Insight]:
        """Find and report significant correlations."""
        insights = []
        
        numeric_df = df.select_dtypes(include=[np.number])
        
        if len(numeric_df.columns) < 2:
            return insights
        
        corr_matrix = numeric_df.corr().abs()
        
        # Find high correlations
        high_corr_pairs = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                corr_val = corr_matrix.iloc[i, j]
                if corr_val > 0.7:
                    high_corr_pairs.append({
                        'col1': corr_matrix.columns[i],
                        'col2': corr_matrix.columns[j],
                        'correlation': corr_val
                    })
        
        # Sort by correlation strength
        high_corr_pairs.sort(key=lambda x: x['correlation'], reverse=True)
        
        # Report top correlations
        for pair in high_corr_pairs[:3]:
            corr_strength = "very strong" if pair['correlation'] > 0.9 else "strong"
            
            insights.append(Insight(
                type="correlation",
                title=f"{corr_strength.capitalize()} Correlation Detected",
                description=f"'{pair['col1']}' and '{pair['col2']}' are {corr_strength}ly correlated "
                          f"(r = {pair['correlation']:.3f}).",
                confidence=pair['correlation'],
                severity="info",
                category="correlation",
                recommendation="These variables move together. Consider one as a predictor for the other." 
                          if pair['correlation'] > 0.8 else "Monitor both metrics together.",
                data_points=pair
            ))
        
        return insights
    
    def _analyze_time_series(self, df: pd.DataFrame) -> List[Insight]:
        """Analyze time series patterns."""
        insights = []
        
        # Find datetime columns
        date_cols = df.select_dtypes(include=['datetime64']).columns
        
        # Also check for string columns that might be dates
        for col in df.select_dtypes(include=['object']).columns:
            try:
                pd.to_datetime(df[col].iloc[0])
                date_cols = date_cols.append(pd.Index([col]))
            except:
                pass
        
        if len(date_cols) == 0:
            return insights
        
        # Find numeric columns to analyze with dates
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for date_col in date_cols[:1]:  # Analyze first date column
            for num_col in numeric_cols[:3]:  # And first 3 numeric columns
                try:
                    if date_col in df.select_dtypes(include=['object']):
                        dates = pd.to_datetime(df[date_col])
                    else:
                        dates = df[date_col]
                    
                    series = df[num_col]
                    
                    # Check for trend
                    trend_info = self.pattern_detector.detect_trends(series)
                    
                    if trend_info['strength'] > 0.5:
                        trend_desc = "strongly increasing" if trend_info['trend'] == 'increasing' else "strongly decreasing" if trend_info['trend'] == 'decreasing' else "stable"
                        
                        insights.append(Insight(
                            type="trend",
                            title=f"{trend_desc.capitalize()} Trend in '{num_col}'",
                            description=f"'{num_col}' shows a {trend_desc} trend over time. "
                                      f"Overall change: {trend_info['percent_change']:.1f}% "
                                      f"(correlation: {trend_info['correlation']:.2f}).",
                            confidence=trend_info['strength'],
                            severity="info" if abs(trend_info['percent_change']) < 50 else "warning",
                            category="time_series",
                            recommendation="Review period-over-period metrics and investigate drivers."
                                          if trend_info['trend'] != 'stable' else "Continue monitoring this metric.",
                            data_points=trend_info
                        ))
                    
                    # Check for seasonality
                    if len(series) >= 30:
                        seasonality = self.pattern_detector.detect_seasonality(series, dates)
                        
                        if seasonality['has_seasonality']:
                            insights.append(Insight(
                                type="seasonality",
                                title=f"Seasonal Pattern Detected in '{num_col}'",
                                description=f"'{num_col}' shows seasonal patterns. "
                                          f"Peak performance: {seasonality.get('peak_day') or seasonality.get('peak_month')}.",
                                confidence=0.8,
                                severity="info",
                                category="time_series",
                                recommendation="Plan capacity and resources around seasonal patterns.",
                                data_points=seasonality
                            ))
                
                except Exception as e:
                    continue
        
        return insights
    
    def _analyze_categorical(self, df: pd.DataFrame) -> List[Insight]:
        """Analyze categorical distributions."""
        insights = []
        
        cat_cols = df.select_dtypes(include=['object']).columns
        
        for col in cat_cols[:3]:
            value_counts = df[col].value_counts()
            
            if len(value_counts) < 2:
                continue
            
            # Calculate concentration
            top_share = value_counts.iloc[0] / value_counts.sum() * 100
            
            if top_share > 50:
                insights.append(Insight(
                    type="concentration",
                    title=f"High Concentration in '{col}'",
                    description=f"'{value_counts.index[0]}' dominates '{col}' with {top_share:.1f}% of all records. "
                              f"Only {len(value_counts)} unique values found.",
                    confidence=0.9,
                    severity="info",
                    category="categorical",
                    recommendation="Consider if this concentration represents business reality or data collection bias.",
                    data_points={
                        "top_category": value_counts.index[0],
                        "top_percentage": top_share,
                        "unique_count": len(value_counts)
                    }
                ))
            
            # Check for imbalance
            if len(value_counts) > 10:
                rare_categories = value_counts[value_counts < value_counts.sum() * 0.01]
                
                if len(rare_categories) > 5:
                    insights.append(Insight(
                        type="imbalance",
                        title=f"Category Imbalance in '{col}'",
                        description=f"'{col}' has {len(rare_categories)} rare categories (<1% each). "
                                  f"Consider grouping rare categories into 'Other'.",
                        confidence=0.85,
                        severity="info",
                        category="categorical",
                        recommendation="Consolidate rare categories or investigate why they have few records.",
                        data_points={
                            "total_categories": len(value_counts),
                            "rare_categories": len(rare_categories)
                        }
                    ))
        
        return insights
    
    def _detect_anomalies(self, df: pd.DataFrame) -> List[Insight]:
        """Detect anomalies in the data."""
        insights = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols[:3]:
            series = df[col].dropna()
            
            if len(series) < 20:
                continue
            
            outlier_info = self.pattern_detector.detect_outliers(series)
            
            if outlier_info['has_significant_outliers']:
                severity = "critical" if outlier_info['outlier_percentage'] > 5 else "warning"
                
                insights.append(Insight(
                    type="anomaly",
                    title=f"Outliers Detected in '{col}'",
                    description=f"Found {outlier_info['outlier_count']} outliers in '{col}' "
                              f"({outlier_info['outlier_percentage']:.1f}% of data). "
                              f"Range: {outlier_info['min_outlier']:.2f} to {outlier_info['max_outlier']:.2f}.",
                    confidence=0.9,
                    severity=severity,
                    category="anomaly",
                    recommendation="Review outliers for data entry errors or special cases. "
                                  "Consider winsorization if legitimate extreme values.",
                    data_points=outlier_info
                ))
        
        return insights
    
    def generate_executive_summary(self, insights: List[Insight]) -> str:
        """Generate executive summary from insights."""
        critical = [i for i in insights if i.severity == 'critical']
        warnings = [i for i in insights if i.severity == 'warning']
        infos = [i for i in insights if i.severity == 'info']
        
        summary = []
        summary.append("# Executive Summary\n")
        summary.append(f"**Total Insights Generated:** {len(insights)}\n")
        summary.append(f"- Critical Issues: {len(critical)}\n")
        summary.append(f"- Warnings: {len(warnings)}\n")
        summary.append(f"- Informational: {len(infos)}\n")
        
        if critical:
            summary.append("\n## 🚨 Critical Issues (Immediate Action Required)\n")
            for i, insight in enumerate(critical[:3], 1):
                summary.append(f"{i}. **{insight.title}**\n")
                summary.append(f"   {insight.description}\n")
                summary.append(f"   *Recommendation: {insight.recommendation}*\n")
        
        if warnings:
            summary.append("\n## ⚠️  Warnings (Review Recommended)\n")
            for i, insight in enumerate(warnings[:3], 1):
                summary.append(f"{i}. **{insight.title}**\n")
                summary.append(f"   {insight.description}\n")
        
        if infos:
            summary.append("\n## 💡 Key Insights\n")
            for i, insight in enumerate(infos[:3], 1):
                summary.append(f"{i}. **{insight.title}**\n")
                summary.append(f"   {insight.description}\n")
        
        return "\n".join(summary)
    
    def get_insights_by_category(self, dataset_name: str, 
                                 category: str) -> List[Insight]:
        """Get insights filtered by category."""
        insights = self.insights_cache.get(dataset_name, [])
        return [i for i in insights if i.category == category]
    
    def get_top_insights(self, dataset_name: str, n: int = 5) -> List[Insight]:
        """Get top N most important insights."""
        insights = self.insights_cache.get(dataset_name, [])
        
        # Sort by severity and confidence
        severity_order = {'critical': 0, 'warning': 1, 'info': 2}
        sorted_insights = sorted(
            insights, 
            key=lambda x: (severity_order.get(x.severity, 3), -x.confidence)
        )
        
        return sorted_insights[:n]


# Global instance
local_ai_agent = LocalAIAgent()

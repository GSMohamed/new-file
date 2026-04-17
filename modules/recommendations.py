"""
Smart Recommendations Engine Module
Provides suggested visualizations, similar datasets, and analysis recommendations
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
from collections import defaultdict
import difflib


@dataclass
class VisualizationRecommendation:
    """Recommended visualization."""
    chart_type: str
    title: str
    description: str
    columns_used: List[str]
    confidence: float
    reason: str
    preview_code: str


@dataclass
class DatasetSimilarity:
    """Similarity score between datasets."""
    dataset_id: str
    dataset_name: str
    similarity_score: float
    matching_columns: List[str]
    common_schema: List[str]
    reason: str


@dataclass
class AnalysisRecommendation:
    """Recommended analysis to perform."""
    analysis_type: str
    title: str
    description: str
    required_columns: List[str]
    optional_columns: List[str]
    expected_outcome: str
    confidence: float


class VisualizationRecommender:
    """Recommend visualizations based on data characteristics."""
    
    CHART_TYPES = {
        'bar': {'requires': ['category', 'numeric'], 'max_categories': 50},
        'line': {'requires': ['datetime', 'numeric'], 'min_points': 10},
        'scatter': {'requires': ['numeric', 'numeric'], 'min_points': 50},
        'pie': {'requires': ['category', 'numeric'], 'max_categories': 10},
        'histogram': {'requires': ['numeric'], 'min_points': 100},
        'box': {'requires': ['category', 'numeric']},
        'heatmap': {'requires': ['category', 'category', 'numeric']},
        'bubble': {'requires': ['numeric', 'numeric', 'numeric']},
        'treemap': {'requires': ['hierarchy', 'numeric']},
        'funnel': {'requires': ['ordered_category', 'numeric']}
    }
    
    def __init__(self):
        self.recommendations: List[VisualizationRecommendation] = []
    
    def analyze_dataframe(self, df: pd.DataFrame,
                         dataset_name: str = "dataset") -> List[VisualizationRecommendation]:
        """
        Analyze DataFrame and recommend visualizations.
        
        Returns:
            List of visualization recommendations
        """
        self.recommendations = []
        
        # Analyze column types
        column_types = self._classify_columns(df)
        
        # Check each chart type
        for chart_type, requirements in self.CHART_TYPES.items():
            rec = self._check_chart_type(df, column_types, chart_type, requirements, dataset_name)
            if rec:
                self.recommendations.append(rec)
        
        # Sort by confidence
        self.recommendations.sort(key=lambda x: x.confidence, reverse=True)
        
        return self.recommendations[:5]  # Top 5
    
    def _classify_columns(self, df: pd.DataFrame) -> Dict[str, str]:
        """Classify columns by type."""
        types = {}
        
        for col in df.columns:
            if df[col].dtype == 'datetime64[ns]':
                types[col] = 'datetime'
            elif df[col].dtype in ['int64', 'float64']:
                # Check if it might be a category
                if df[col].nunique() < 20:
                    types[col] = 'category_numeric'
                else:
                    types[col] = 'numeric'
            elif df[col].dtype == 'object':
                if df[col].nunique() < 50:
                    types[col] = 'category'
                else:
                    types[col] = 'text'
        
        return types
    
    def _check_chart_type(self, df: pd.DataFrame,
                         column_types: Dict[str, str],
                         chart_type: str,
                         requirements: Dict,
                         dataset_name: str) -> Optional[VisualizationRecommendation]:
        """Check if chart type is suitable for data."""
        
        if chart_type == 'bar':
            # Needs category + numeric
            cats = [c for c, t in column_types.items() if t in ['category', 'category_numeric']]
            nums = [c for c, t in column_types.items() if t == 'numeric']
            
            if cats and nums:
                cat_col = cats[0]
                num_col = nums[0]
                
                if df[cat_col].nunique() <= requirements['max_categories']:
                    return VisualizationRecommendation(
                        chart_type='bar',
                        title=f'{num_col} by {cat_col}',
                        description=f'Compare {num_col} across different {cat_col} categories',
                        columns_used=[cat_col, num_col],
                        confidence=0.9,
                        reason='Categorical data with numeric metric - perfect for bar chart',
                        preview_code=f"px.bar(df, x='{cat_col}', y='{num_col}')"
                    )
        
        elif chart_type == 'line':
            # Needs datetime + numeric
            dates = [c for c, t in column_types.items() if t == 'datetime']
            nums = [c for c, t in column_types.items() if t == 'numeric']
            
            if dates and nums:
                date_col = dates[0]
                num_col = nums[0]
                
                if len(df) >= requirements['min_points']:
                    return VisualizationRecommendation(
                        chart_type='line',
                        title=f'{num_col} Over Time',
                        description=f'Trend of {num_col} over time',
                        columns_used=[date_col, num_col],
                        confidence=0.95,
                        reason='Time series data detected - line chart recommended',
                        preview_code=f"px.line(df, x='{date_col}', y='{num_col}')"
                    )
        
        elif chart_type == 'scatter':
            # Needs two numeric columns
            nums = [c for c, t in column_types.items() if t == 'numeric']
            
            if len(nums) >= 2:
                return VisualizationRecommendation(
                    chart_type='scatter',
                    title=f'{nums[0]} vs {nums[1]}',
                    description=f'Relationship between {nums[0]} and {nums[1]}',
                    columns_used=[nums[0], nums[1]],
                    confidence=0.85,
                    reason='Two numeric variables - scatter plot shows correlation',
                    preview_code=f"px.scatter(df, x='{nums[0]}', y='{nums[1]}')"
                )
        
        elif chart_type == 'pie':
            # Needs category with few values + numeric
            cats = [c for c, t in column_types.items() 
                   if t == 'category' and df[c].nunique() <= requirements['max_categories']]
            nums = [c for c, t in column_types.items() if t == 'numeric']
            
            if cats and nums:
                return VisualizationRecommendation(
                    chart_type='pie',
                    title=f'Distribution by {cats[0]}',
                    description=f'Proportion of {nums[0]} by {cats[0]}',
                    columns_used=[cats[0], nums[0]],
                    confidence=0.8,
                    reason=f'Small category count ({df[cats[0]].nunique()}) ideal for pie chart',
                    preview_code=f"px.pie(df, values='{nums[0]}', names='{cats[0]}')"
                )
        
        elif chart_type == 'histogram':
            nums = [c for c, t in column_types.items() if t == 'numeric']
            
            if nums and len(df) >= requirements['min_points']:
                return VisualizationRecommendation(
                    chart_type='histogram',
                    title=f'{nums[0]} Distribution',
                    description=f'Distribution of {nums[0]} values',
                    columns_used=[nums[0]],
                    confidence=0.88,
                    reason='Numeric data with sufficient points for distribution analysis',
                    preview_code=f"px.histogram(df, x='{nums[0]}')"
                )
        
        elif chart_type == 'heatmap':
            # Needs two categoricals + numeric
            cats = [c for c, t in column_types.items() if t in ['category', 'category_numeric']]
            nums = [c for c, t in column_types.items() if t == 'numeric']
            
            if len(cats) >= 2 and nums:
                return VisualizationRecommendation(
                    chart_type='heatmap',
                    title=f'{nums[0]} by {cats[0]} and {cats[1]}',
                    description=f'Heatmap showing {nums[0]} across {cats[0]} and {cats[1]}',
                    columns_used=[cats[0], cats[1], nums[0]],
                    confidence=0.75,
                    reason='Two categorical dimensions with numeric metric',
                    preview_code=f"px.density_heatmap(df, x='{cats[0]}', y='{cats[1]}', z='{nums[0]}')"
                )
        
        return None


class DatasetSimilarityFinder:
    """Find similar datasets based on schema and content."""
    
    def __init__(self):
        self.dataset_index: Dict[str, Dict] = {}
    
    def index_dataset(self, dataset_id: str, dataset_name: str,
                     df: pd.DataFrame, metadata: Dict = None):
        """Index a dataset for similarity search."""
        schema_signature = self._generate_schema_signature(df)
        
        self.dataset_index[dataset_id] = {
            'id': dataset_id,
            'name': dataset_name,
            'columns': list(df.columns),
            'dtypes': {c: str(df[c].dtype) for c in df.columns},
            'schema_signature': schema_signature,
            'sample_values': {c: df[c].dropna().head(5).tolist() for c in df.columns},
            'row_count': len(df),
            'metadata': metadata or {}
        }
    
    def _generate_schema_signature(self, df: pd.DataFrame) -> str:
        """Generate schema signature for comparison."""
        schema_parts = []
        for col in sorted(df.columns):
            dtype = str(df[col].dtype)
            cardinality = df[col].nunique()
            schema_parts.append(f"{col}:{dtype}:{cardinality}")
        return "|".join(schema_parts)
    
    def find_similar_datasets(self, query_dataset_id: str,
                             min_similarity: float = 0.3) -> List[DatasetSimilarity]:
        """Find datasets similar to query dataset."""
        if query_dataset_id not in self.dataset_index:
            return []
        
        query_dataset = self.dataset_index[query_dataset_id]
        similarities = []
        
        for dataset_id, dataset in self.dataset_index.items():
            if dataset_id == query_dataset_id:
                continue
            
            score, matching_cols, reason = self._calculate_similarity(
                query_dataset, dataset
            )
            
            if score >= min_similarity:
                similarities.append(DatasetSimilarity(
                    dataset_id=dataset_id,
                    dataset_name=dataset['name'],
                    similarity_score=score,
                    matching_columns=matching_cols,
                    common_schema=list(set(query_dataset['columns']) & set(dataset['columns'])),
                    reason=reason
                ))
        
        # Sort by similarity
        similarities.sort(key=lambda x: x.similarity_score, reverse=True)
        return similarities[:10]
    
    def _calculate_similarity(self, dataset1: Dict,
                             dataset2: Dict) -> Tuple[float, List[str], str]:
        """Calculate similarity between two datasets."""
        cols1 = set(dataset1['columns'])
        cols2 = set(dataset2['columns'])
        
        # Jaccard similarity for columns
        intersection = cols1 & cols2
        union = cols1 | cols2
        
        if not union:
            return 0.0, [], "No common columns"
        
        column_score = len(intersection) / len(union)
        
        # Check data type compatibility
        type_matches = 0
        for col in intersection:
            if dataset1['dtypes'].get(col) == dataset2['dtypes'].get(col):
                type_matches += 1
        
        type_score = type_matches / len(intersection) if intersection else 0
        
        # Combined score
        score = (column_score * 0.6) + (type_score * 0.4)
        
        # Generate reason
        if score > 0.8:
            reason = f"Very similar schema with {len(intersection)} matching columns"
        elif score > 0.5:
            reason = f"Compatible schema with {len(intersection)} shared columns"
        else:
            reason = f"Some overlap with {len(intersection)} common columns"
        
        return score, list(intersection), reason
    
    def search_by_column(self, column_name: str) -> List[Dict]:
        """Search datasets containing specific column."""
        results = []
        
        for dataset_id, dataset in self.dataset_index.items():
            # Exact match
            if column_name in dataset['columns']:
                results.append({
                    'dataset_id': dataset_id,
                    'dataset_name': dataset['name'],
                    'match_type': 'exact',
                    'column_type': dataset['dtypes'].get(column_name)
                })
            # Similar match
            else:
                similar_cols = [c for c in dataset['columns']
                              if difflib.SequenceMatcher(None, column_name, c).ratio() > 0.8]
                if similar_cols:
                    results.append({
                        'dataset_id': dataset_id,
                        'dataset_name': dataset['name'],
                        'match_type': 'similar',
                        'similar_columns': similar_cols
                    })
        
        return results


class AnalysisRecommender:
    """Recommend analyses based on data."""
    
    ANALYSIS_TYPES = {
        'correlation': {
            'requires': ['numeric', 'numeric'],
            'description': 'Find relationships between numeric variables'
        },
        'segmentation': {
            'requires': ['category', 'numeric'],
            'description': 'Group data by categories and compare metrics'
        },
        'trend_analysis': {
            'requires': ['datetime', 'numeric'],
            'description': 'Analyze trends over time'
        },
        'outlier_detection': {
            'requires': ['numeric'],
            'description': 'Identify unusual values'
        },
        'forecasting': {
            'requires': ['datetime', 'numeric'],
            'description': 'Predict future values'
        },
        'cohort_analysis': {
            'requires': ['datetime', 'category'],
            'description': 'Analyze user/customer retention'
        }
    }
    
    def recommend_analyses(self, df: pd.DataFrame) -> List[AnalysisRecommendation]:
        """Recommend analyses for DataFrame."""
        recommendations = []
        
        column_types = self._analyze_column_types(df)
        
        for analysis_type, config in self.ANALYSIS_TYPES.items():
            rec = self._check_analysis_type(df, column_types, analysis_type, config)
            if rec:
                recommendations.append(rec)
        
        return sorted(recommendations, key=lambda x: x.confidence, reverse=True)
    
    def _analyze_column_types(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """Categorize columns by type."""
        types = defaultdict(list)
        
        for col in df.columns:
            if df[col].dtype == 'datetime64[ns]':
                types['datetime'].append(col)
            elif df[col].dtype in ['int64', 'float64']:
                types['numeric'].append(col)
            elif df[col].dtype == 'object':
                if df[col].nunique() < 50:
                    types['category'].append(col)
                else:
                    types['text'].append(col)
        
        return dict(types)
    
    def _check_analysis_type(self, df: pd.DataFrame,
                            column_types: Dict[str, List[str]],
                            analysis_type: str,
                            config: Dict) -> Optional[AnalysisRecommendation]:
        """Check if analysis type is applicable."""
        
        if analysis_type == 'correlation':
            nums = column_types.get('numeric', [])
            if len(nums) >= 2:
                return AnalysisRecommendation(
                    analysis_type='correlation',
                    title='Correlation Analysis',
                    description='Find relationships between numeric variables',
                    required_columns=nums[:2],
                    optional_columns=nums[2:],
                    expected_outcome='Correlation matrix and scatter plots',
                    confidence=min(len(nums) / 5, 1.0)
                )
        
        elif analysis_type == 'trend_analysis':
            dates = column_types.get('datetime', [])
            nums = column_types.get('numeric', [])
            if dates and nums:
                return AnalysisRecommendation(
                    analysis_type='trend_analysis',
                    title='Trend Analysis',
                    description='Analyze trends over time',
                    required_columns=[dates[0], nums[0]],
                    optional_columns=nums[1:],
                    expected_outcome='Trend lines and seasonality detection',
                    confidence=0.9
                )
        
        elif analysis_type == 'segmentation':
            cats = column_types.get('category', [])
            nums = column_types.get('numeric', [])
            if cats and nums:
                return AnalysisRecommendation(
                    analysis_type='segmentation',
                    title='Segmentation Analysis',
                    description='Group data by categories and compare',
                    required_columns=[cats[0], nums[0]],
                    optional_columns=cats[1:] + nums[1:],
                    expected_outcome='Grouped statistics and comparisons',
                    confidence=0.85
                )
        
        elif analysis_type == 'outlier_detection':
            nums = column_types.get('numeric', [])
            if nums:
                return AnalysisRecommendation(
                    analysis_type='outlier_detection',
                    title='Outlier Detection',
                    description='Identify unusual values',
                    required_columns=[nums[0]],
                    optional_columns=nums[1:],
                    expected_outcome='List of outliers and visualizations',
                    confidence=0.8
                )
        
        return None


class SmartRecommendationEngine:
    """Main recommendation engine combining all recommenders."""
    
    def __init__(self):
        self.viz_recommender = VisualizationRecommender()
        self.similarity_finder = DatasetSimilarityFinder()
        self.analysis_recommender = AnalysisRecommender()
    
    def get_full_recommendations(self, df: pd.DataFrame,
                               dataset_id: str = None,
                               dataset_name: str = "dataset") -> Dict[str, Any]:
        """Get all types of recommendations."""
        return {
            'visualizations': self.viz_recommender.analyze_dataframe(df, dataset_name),
            'analyses': self.analysis_recommender.recommend_analyses(df),
            'similar_datasets': (self.similarity_finder.find_similar_datasets(dataset_id)
                               if dataset_id else []),
            'timestamp': datetime.now().isoformat()
        }
    
    def index_and_recommend_similar(self, dataset_id: str,
                                    dataset_name: str,
                                    df: pd.DataFrame) -> List[DatasetSimilarity]:
        """Index dataset and find similar ones."""
        self.similarity_finder.index_dataset(dataset_id, dataset_name, df)
        return self.similarity_finder.find_similar_datasets(dataset_id)


# Global instance
recommendation_engine = SmartRecommendationEngine()


# Convenience functions
def recommend_charts(df: pd.DataFrame) -> List[VisualizationRecommendation]:
    """Quick function to get chart recommendations."""
    return recommendation_engine.viz_recommender.analyze_dataframe(df)


def find_similar_data(df: pd.DataFrame, dataset_id: str,
                     dataset_name: str) -> List[DatasetSimilarity]:
    """Quick function to find similar datasets."""
    return recommendation_engine.index_and_recommend_similar(
        dataset_id, dataset_name, df
    )


def suggest_analyses(df: pd.DataFrame) -> List[AnalysisRecommendation]:
    """Quick function to get analysis recommendations."""
    return recommendation_engine.analysis_recommender.recommend_analyses(df)

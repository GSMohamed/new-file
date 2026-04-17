"""
Interactive Data Explorer Module
Provides drill-down, cross-filtering, pivot tables, and interactive data exploration
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Tuple, Any, Callable, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import json


@dataclass
class FilterState:
    """Current filter state for cross-filtering."""
    column: str
    values: List[Any]
    operator: str = 'in'  # 'in', 'equals', 'range', 'contains'
    
@dataclass
class DrillDownState:
    """Drill-down navigation state."""
    hierarchy: List[str]  # Column hierarchy for drill-down
    current_level: int
    path: List[Any]  # Current drill-down path
    
@dataclass
class PivotConfig:
    """Pivot table configuration."""
    rows: List[str]
    columns: List[str]
    values: List[str]
    agg_func: str = 'sum'
    filters: Dict[str, List[Any]] = field(default_factory=dict)


class InteractiveDataExplorer:
    """Main interactive data exploration engine."""
    
    def __init__(self, df: pd.DataFrame):
        self.original_df = df.copy()
        self.filtered_df = df.copy()
        self.active_filters: List[FilterState] = []
        self.selection_history: List[pd.DataFrame] = []
        self.drill_down_state: Optional[DrillDownState] = None
        
    def apply_filter(self, column: str, values: List[Any], 
                    operator: str = 'in') -> 'InteractiveDataExplorer':
        """
        Apply cross-filter to data.
        
        Args:
            column: Column to filter
            values: Values to filter by
            operator: Filter operator
            
        Returns:
            Self for chaining
        """
        filter_state = FilterState(column=column, values=values, operator=operator)
        self.active_filters.append(filter_state)
        
        # Apply filter
        if operator == 'in':
            self.filtered_df = self.filtered_df[self.filtered_df[column].isin(values)]
        elif operator == 'equals':
            self.filtered_df = self.filtered_df[self.filtered_df[column] == values[0]]
        elif operator == 'range' and len(values) == 2:
            self.filtered_df = self.filtered_df[
                (self.filtered_df[column] >= values[0]) & 
                (self.filtered_df[column] <= values[1])
            ]
        elif operator == 'contains':
            self.filtered_df = self.filtered_df[
                self.filtered_df[column].astype(str).str.contains(str(values[0]))
            ]
        
        # Save history
        self.selection_history.append(self.filtered_df.copy())
        
        return self
    
    def clear_filters(self) -> 'InteractiveDataExplorer':
        """Clear all active filters."""
        self.active_filters = []
        self.filtered_df = self.original_df.copy()
        self.selection_history = []
        return self
    
    def undo_filter(self) -> 'InteractiveDataExplorer':
        """Undo last filter."""
        if len(self.selection_history) > 1:
            self.selection_history.pop()
            self.filtered_df = self.selection_history[-1].copy()
            self.active_filters.pop()
        else:
            self.clear_filters()
        return self
    
    def create_drill_down(self, hierarchy: List[str]) -> 'InteractiveDataExplorer':
        """
        Initialize drill-down with hierarchy.
        
        Args:
            hierarchy: List of columns for drill-down levels
        """
        self.drill_down_state = DrillDownState(
            hierarchy=hierarchy,
            current_level=0,
            path=[]
        )
        return self
    
    def drill_down(self, value: Any) -> pd.DataFrame:
        """
        Drill down to next level.
        
        Args:
            value: Value selected at current level
            
        Returns:
            Filtered DataFrame for next level
        """
        if not self.drill_down_state:
            return self.filtered_df
        
        state = self.drill_down_state
        
        if state.current_level >= len(state.hierarchy):
            return self.filtered_df
        
        # Get current level column
        current_col = state.hierarchy[state.current_level]
        
        # Filter to selected value
        filtered = self.filtered_df[self.filtered_df[current_col] == value]
        
        # Update state
        state.path.append(value)
        state.current_level += 1
        
        self.filtered_df = filtered
        return filtered
    
    def drill_up(self) -> pd.DataFrame:
        """Go up one level in drill-down."""
        if not self.drill_down_state or self.drill_down_state.current_level == 0:
            return self.filtered_df
        
        state = self.drill_down_state
        state.current_level -= 1
        state.path.pop()
        
        # Rebuild filter from path
        self.filtered_df = self.original_df.copy()
        for i, value in enumerate(state.path):
            col = state.hierarchy[i]
            self.filtered_df = self.filtered_df[self.filtered_df[col] == value]
        
        return self.filtered_df
    
    def get_drill_down_summary(self) -> Dict[str, Any]:
        """Get current drill-down summary."""
        if not self.drill_down_state:
            return {'active': False}
        
        state = self.drill_down_state
        return {
            'active': True,
            'hierarchy': state.hierarchy,
            'current_level': state.current_level,
            'path': state.path,
            'can_go_deeper': state.current_level < len(state.hierarchy),
            'can_go_up': state.current_level > 0
        }
    
    def create_pivot_table(self, config: PivotConfig) -> pd.DataFrame:
        """
        Create pivot table with configuration.
        
        Args:
            config: Pivot configuration
            
        Returns:
            Pivot table DataFrame
        """
        # Apply filters
        df = self.filtered_df.copy()
        for col, values in config.filters.items():
            df = df[df[col].isin(values)]
        
        # Create pivot
        pivot = pd.pivot_table(
            df,
            values=config.values,
            index=config.rows,
            columns=config.columns,
            aggfunc=config.agg_func,
            fill_value=0,
            margins=True,
            margins_name='Total'
        )
        
        return pivot
    
    def create_slicer(self, column: str, top_n: Optional[int] = None) -> go.Figure:
        """
        Create interactive slicer (filter control) for column.
        
        Args:
            column: Column to create slicer for
            top_n: Show only top N values
            
        Returns:
            Plotly figure for slicer
        """
        value_counts = self.filtered_df[column].value_counts()
        
        if top_n:
            value_counts = value_counts.head(top_n)
        
        fig = go.Figure(data=[
            go.Bar(
                x=value_counts.index.astype(str),
                y=value_counts.values,
                marker_color='#4ade80',
                text=value_counts.values,
                textposition='auto',
                hovertemplate='<b>%{x}</b><br>Count: %{y}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title=f'{column} Slicer',
            xaxis_title=column,
            yaxis_title='Count',
            template='plotly_dark',
            height=300,
            margin=dict(l=40, r=40, t=50, b=40)
        )
        
        return fig
    
    def create_cross_filter_dashboard(self, 
                                     dimensions: List[str],
                                     metric: str,
                                     chart_type: str = 'bar') -> go.Figure:
        """
        Create dashboard with cross-filtering capabilities.
        
        Args:
            dimensions: Columns to create filters for
            metric: Metric to display
            chart_type: Type of main chart
            
        Returns:
            Plotly figure with subplots for each dimension
        """
        n_dims = len(dimensions)
        
        # Create subplots
        fig = make_subplots(
            rows=n_dims + 1,
            cols=1,
            subplot_titles=[f'{dim} Filter' for dim in dimensions] + ['Main Chart'],
            vertical_spacing=0.08,
            row_heights=[0.15] * n_dims + [0.4]
        )
        
        # Add slicer for each dimension
        for i, dim in enumerate(dimensions, 1):
            counts = self.filtered_df[dim].value_counts().head(10)
            
            fig.add_trace(
                go.Bar(
                    x=counts.index.astype(str),
                    y=counts.values,
                    name=dim,
                    marker_color='#4ade80',
                    text=counts.values,
                    textposition='outside',
                    showlegend=False
                ),
                row=i, col=1
            )
        
        # Add main chart
        if chart_type == 'bar':
            main_data = self.filtered_df.groupby(dimensions[0])[metric].sum().sort_values(ascending=False).head(20)
            fig.add_trace(
                go.Bar(
                    x=main_data.index.astype(str),
                    y=main_data.values,
                    name=metric,
                    marker_color='#60a5fa',
                    showlegend=False
                ),
                row=n_dims + 1, col=1
            )
        elif chart_type == 'line':
            main_data = self.filtered_df.groupby(dimensions[0])[metric].sum()
            fig.add_trace(
                go.Scatter(
                    x=main_data.index.astype(str),
                    y=main_data.values,
                    mode='lines+markers',
                    name=metric,
                    line=dict(color='#60a5fa'),
                    showlegend=False
                ),
                row=n_dims + 1, col=1
            )
        
        fig.update_layout(
            title='Cross-Filter Dashboard',
            template='plotly_dark',
            height=800,
            showlegend=False
        )
        
        return fig
    
    def create_data_heatmap(self, row_col: str, col_col: str, 
                           value_col: str) -> go.Figure:
        """Create interactive heatmap."""
        pivot = pd.pivot_table(
            self.filtered_df,
            values=value_col,
            index=row_col,
            columns=col_col,
            aggfunc='sum',
            fill_value=0
        )
        
        fig = px.imshow(
            pivot,
            text_auto=True,
            aspect='auto',
            color_continuous_scale='Viridis',
            title=f'{value_col} by {row_col} and {col_col}'
        )
        
        fig.update_layout(
            template='plotly_dark',
            height=600
        )
        
        return fig
    
    def get_filter_summary(self) -> Dict[str, Any]:
        """Get summary of active filters."""
        return {
            'active_filters': len(self.active_filters),
            'filters': [
                {
                    'column': f.column,
                    'values': f.values,
                    'operator': f.operator
                }
                for f in self.active_filters
            ],
            'original_rows': len(self.original_df),
            'filtered_rows': len(self.filtered_df),
            'filter_percentage': (len(self.filtered_df) / len(self.original_df)) * 100
        }
    
    def export_current_view(self, format: str = 'csv') -> Any:
        """Export current filtered view."""
        if format == 'csv':
            return self.filtered_df.to_csv(index=False)
        elif format == 'excel':
            return self.filtered_df.to_excel(index=False)
        elif format == 'json':
            return self.filtered_df.to_json(orient='records')
        else:
            return self.filtered_df


class SmartPivotBuilder:
    """Intelligent pivot table builder with suggestions."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        
    def suggest_pivot_config(self) -> List[PivotConfig]:
        """Suggest pivot configurations based on data types."""
        suggestions = []
        
        # Get column types
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = self.df.select_dtypes(include=['object', 'category']).columns.tolist()
        date_cols = self.df.select_dtypes(include=['datetime64']).columns.tolist()
        
        # Suggestion 1: Time-based analysis
        if date_cols and numeric_cols:
            for date_col in date_cols[:1]:
                for num_col in numeric_cols[:1]:
                    suggestions.append(PivotConfig(
                        rows=[date_col],
                        columns=[],
                        values=[num_col],
                        agg_func='sum'
                    ))
        
        # Suggestion 2: Categorical breakdown
        if len(categorical_cols) >= 1 and numeric_cols:
            suggestions.append(PivotConfig(
                rows=categorical_cols[:2],
                columns=[],
                values=[numeric_cols[0]],
                agg_func='sum'
            ))
        
        # Suggestion 3: Cross-tabulation
        if len(categorical_cols) >= 2 and numeric_cols:
            suggestions.append(PivotConfig(
                rows=[categorical_cols[0]],
                columns=[categorical_cols[1]],
                values=[numeric_cols[0]],
                agg_func='mean'
            ))
        
        return suggestions
    
    def auto_detect_hierarchy(self) -> List[str]:
        """Auto-detect drill-down hierarchy."""
        hierarchy = []
        
        # Look for common hierarchical patterns
        col_lower = [c.lower() for c in self.df.columns]
        
        # Geography hierarchy
        geo_patterns = [
            ['country', 'region', 'city'],
            ['continent', 'country', 'city'],
            ['region', 'state', 'city']
        ]
        
        for pattern in geo_patterns:
            if all(p in col_lower for p in pattern):
                hierarchy = [self.df.columns[col_lower.index(p)] for p in pattern]
                return hierarchy
        
        # Time hierarchy
        time_patterns = [
            ['year', 'month', 'day'],
            ['year', 'quarter', 'month'],
            ['year', 'month']
        ]
        
        for pattern in time_patterns:
            if all(p in col_lower for p in pattern):
                hierarchy = [self.df.columns[col_lower.index(p)] for p in pattern]
                return hierarchy
        
        # Product hierarchy
        product_patterns = [
            ['category', 'subcategory', 'product'],
            ['department', 'category', 'item']
        ]
        
        for pattern in product_patterns:
            if all(p in col_lower for p in pattern):
                hierarchy = [self.df.columns[col_lower.index(p)] for p in pattern]
                return hierarchy
        
        return hierarchy


class DataSlicerPanel:
    """Create a panel of data slicers for interactive filtering."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.slicers: Dict[str, Any] = {}
        
    def add_slicer(self, column: str, slicer_type: str = 'list'):
        """Add a slicer for column."""
        unique_values = self.df[column].dropna().unique()
        
        if slicer_type == 'list':
            self.slicers[column] = {
                'type': 'list',
                'values': unique_values[:50].tolist(),  # Limit to 50
                'selected': []
            }
        elif slicer_type == 'range' and self.df[column].dtype in ['int64', 'float64']:
            self.slicers[column] = {
                'type': 'range',
                'min': float(self.df[column].min()),
                'max': float(self.df[column].max()),
                'selected': [float(self.df[column].min()), float(self.df[column].max())]
            }
        elif slicer_type == 'date' and self.df[column].dtype == 'datetime64[ns]':
            self.slicers[column] = {
                'type': 'date',
                'min': self.df[column].min(),
                'max': self.df[column].max(),
                'selected': [self.df[column].min(), self.df[column].max()]
            }
    
    def apply_slicers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply all slicer filters to DataFrame."""
        result = df.copy()
        
        for column, slicer in self.slicers.items():
            if column not in result.columns:
                continue
            
            if slicer['type'] == 'list' and slicer['selected']:
                result = result[result[column].isin(slicer['selected'])]
            
            elif slicer['type'] == 'range':
                min_val, max_val = slicer['selected']
                result = result[
                    (result[column] >= min_val) & 
                    (result[column] <= max_val)
                ]
            
            elif slicer['type'] == 'date':
                min_date, max_date = slicer['selected']
                result = result[
                    (result[column] >= min_date) & 
                    (result[column] <= max_date)
                ]
        
        return result
    
    def get_slicer_state(self) -> Dict[str, Any]:
        """Get current state of all slicers."""
        return {
            'slicers': self.slicers,
            'active_filters': sum(1 for s in self.slicers.values() 
                              if s.get('selected'))
        }


# Utility functions
def create_interactive_explorer(df: pd.DataFrame) -> InteractiveDataExplorer:
    """Factory function to create interactive explorer."""
    return InteractiveDataExplorer(df)


def quick_pivot(df: pd.DataFrame, rows: str, values: str, 
               agg: str = 'sum') -> pd.DataFrame:
    """Quick pivot table creation."""
    config = PivotConfig(
        rows=[rows],
        columns=[],
        values=[values],
        agg_func=agg
    )
    explorer = InteractiveDataExplorer(df)
    return explorer.create_pivot_table(config)

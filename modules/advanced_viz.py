"""
Advanced Visualizations Module
Provides advanced chart types: Sankey, Heatmap, Network, Funnel, Geographic maps
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st


class SankeyDiagram:
    """Create Sankey diagrams for flow visualization."""
    
    @staticmethod
    def create_flow_diagram(df: pd.DataFrame, source_col: str, target_col: str, 
                           value_col: str, title: str = "Flow Diagram") -> go.Figure:
        """
        Create Sankey diagram showing flows between categories.
        
        Args:
            df: DataFrame with source, target, and value columns
            source_col: Column name for source nodes
            target_col: Column name for target nodes
            value_col: Column name for flow values
            title: Chart title
        """
        # Get unique nodes
        sources = df[source_col].unique()
        targets = df[target_col].unique()
        
        # Combine and create node list
        all_nodes = list(set(sources) | set(targets))
        node_indices = {node: i for i, node in enumerate(all_nodes)}
        
        # Create links
        link_source = [node_indices[src] for src in df[source_col]]
        link_target = [node_indices[tgt] for tgt in df[target_col]]
        link_value = df[value_col].tolist()
        
        # Create colors
        node_colors = px.colors.qualitative.Set3[:len(all_nodes)]
        
        # Create Sankey diagram
        fig = go.Figure(data=[go.Sankey(
            node=dict(
                pad=15,
                thickness=20,
                line=dict(color="black", width=0.5),
                label=all_nodes,
                color=node_colors
            ),
            link=dict(
                source=link_source,
                target=link_target,
                value=link_value,
                color="rgba(100, 100, 100, 0.4)"
            )
        )])
        
        fig.update_layout(
            title_text=title,
            font_size=12,
            height=600
        )
        
        return fig
    
    @staticmethod
    def create_customer_journey(df: pd.DataFrame, steps: List[str], 
                                values: List[int],
                                title: str = "Customer Journey") -> go.Figure:
        """
        Create customer journey funnel using Sankey.
        
        Args:
            df: DataFrame
            steps: List of step names (e.g., ['Awareness', 'Interest', 'Purchase'])
            values: Number of users at each step
            title: Chart title
        """
        # Create flow data
        source = []
        target = []
        value = []
        
        for i in range(len(steps) - 1):
            source.append(i)
            target.append(i + 1)
            # Flow is the minimum of current and next step
            flow_value = min(values[i], values[i + 1])
            value.append(flow_value)
        
        # Add drop-off flows
        for i in range(len(steps) - 1):
            if values[i] > values[i + 1]:
                source.append(i)
                target.append(len(steps))  # Drop-off node
                value.append(values[i] - values[i + 1])
        
        # Add drop-off node
        all_nodes = steps + ['Drop-off']
        
        fig = go.Figure(data=[go.Sankey(
            node=dict(
                pad=15,
                thickness=20,
                line=dict(color="black", width=0.5),
                label=all_nodes,
                color=["#2E86AB"] * len(steps) + ["#E94F37"]
            ),
            link=dict(
                source=source,
                target=target,
                value=value,
                color=["rgba(46, 134, 171, 0.6)"] * (len(steps) - 1) + 
                      ["rgba(233, 79, 55, 0.6)"] * (len(source) - len(steps) + 1)
            )
        )])
        
        fig.update_layout(title_text=title, font_size=12, height=500)
        return fig


class AdvancedHeatmaps:
    """Create advanced heatmap visualizations."""
    
    @staticmethod
    def create_correlation_heatmap(df: pd.DataFrame, 
                                   title: str = "Correlation Heatmap") -> go.Figure:
        """Create correlation matrix heatmap."""
        numeric_df = df.select_dtypes(include=[np.number])
        corr_matrix = numeric_df.corr()
        
        fig = px.imshow(
            corr_matrix,
            text_auto='.2f',
            aspect="auto",
            color_continuous_scale="RdBu_r",
            title=title,
            zmin=-1,
            zmax=1
        )
        
        fig.update_layout(height=600)
        return fig
    
    @staticmethod
    def create_calendar_heatmap(df: pd.DataFrame, date_col: str, value_col: str,
                                title: str = "Calendar Heatmap") -> go.Figure:
        """
        Create GitHub-style calendar heatmap.
        
        Args:
            df: DataFrame with date and value columns
            date_col: Date column name
            value_col: Value column name
        """
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Extract components
        df['year'] = df[date_col].dt.year
        df['month'] = df[date_col].dt.month
        df['week'] = df[date_col].dt.isocalendar().week
        df['weekday'] = df[date_col].dt.dayofweek
        
        # Pivot for heatmap
        pivot = df.pivot_table(
            values=value_col,
            index='weekday',
            columns='week',
            aggfunc='sum'
        )
        
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        fig = go.Figure(data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=days,
            colorscale='Greens',
            hoverongaps=False,
            text=pivot.values,
            texttemplate='%{text:.0f}',
            textfont={"size": 8}
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Week of Year",
            yaxis_title="Day of Week",
            height=300
        )
        
        return fig
    
    @staticmethod
    def create_clustermap(df: pd.DataFrame, 
                         title: str = "Clustered Heatmap") -> go.Figure:
        """
        Create clustered heatmap with dendrogram.
        """
        from scipy.cluster.hierarchy import linkage, dendrogram
        from scipy.spatial.distance import pdist
        
        numeric_df = df.select_dtypes(include=[np.number])
        
        # Calculate distance and linkage
        distance = pdist(numeric_df.T)
        linkage_matrix = linkage(distance, method='ward')
        
        # Get order from clustering
        from scipy.cluster.hierarchy import leaves_list
        order = leaves_list(linkage_matrix)
        
        # Reorder columns
        reordered_df = numeric_df.iloc[:, order]
        corr = reordered_df.corr()
        
        fig = px.imshow(
            corr,
            text_auto='.2f',
            aspect="auto",
            color_continuous_scale="RdBu_r",
            title=title,
            zmin=-1,
            zmax=1
        )
        
        fig.update_layout(height=700)
        return fig


class NetworkGraph:
    """Create network and graph visualizations."""
    
    @staticmethod
    def create_network(df: pd.DataFrame, source_col: str, target_col: str,
                      weight_col: Optional[str] = None,
                      node_size_col: Optional[str] = None,
                      title: str = "Network Graph") -> go.Figure:
        """
        Create network graph showing relationships.
        
        Args:
            df: DataFrame with source and target columns
            source_col: Source node column
            target_col: Target node column
            weight_col: Optional edge weight column
            node_size_col: Optional node size column
        """
        # Get unique nodes
        sources = df[source_col].unique()
        targets = df[target_col].unique()
        all_nodes = list(set(sources) | set(targets))
        
        # Create node positions (circular layout)
        import math
        n_nodes = len(all_nodes)
        node_positions = {}
        for i, node in enumerate(all_nodes):
            angle = 2 * math.pi * i / n_nodes
            node_positions[node] = (math.cos(angle), math.sin(angle))
        
        # Create edges
        edge_x = []
        edge_y = []
        edge_weights = []
        
        for _, row in df.iterrows():
            source_pos = node_positions[row[source_col]]
            target_pos = node_positions[row[target_col]]
            
            edge_x.extend([source_pos[0], target_pos[0], None])
            edge_y.extend([source_pos[1], target_pos[1], None])
            
            if weight_col:
                edge_weights.append(row[weight_col])
        
        # Create edge trace
        edge_trace = go.Scatter(
            x=edge_x,
            y=edge_y,
            line=dict(width=1, color='#888'),
            hoverinfo='none',
            mode='lines'
        )
        
        # Create node trace
        node_x = []
        node_y = []
        node_text = []
        node_sizes = []
        
        for node in all_nodes:
            pos = node_positions[node]
            node_x.append(pos[0])
            node_y.append(pos[1])
            node_text.append(node)
            
            # Calculate node size
            if node_size_col:
                size = df[df[source_col] == node][node_size_col].sum()
                node_sizes.append(max(20, min(50, size / 10)))
            else:
                # Count connections
                connections = len(df[(df[source_col] == node) | (df[target_col] == node)])
                node_sizes.append(20 + connections * 3)
        
        node_trace = go.Scatter(
            x=node_x,
            y=node_y,
            mode='markers+text',
            text=node_text,
            textposition='top center',
            marker=dict(
                showscale=True,
                colorscale='YlGnBu',
                size=node_sizes,
                color=node_sizes,
                line_width=2
            ),
            hovertemplate='%{text}<br>Connections: %{marker.size}<extra></extra>'
        )
        
        fig = go.Figure(data=[edge_trace, node_trace],
                       layout=go.Layout(
                           title=title,
                           showlegend=False,
                           hovermode='closest',
                           margin=dict(b=20, l=5, r=5, t=40),
                           xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                           yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                           height=700
                       ))
        
        return fig
    
    @staticmethod
    def create_chord_diagram(df: pd.DataFrame, source_col: str, target_col: str,
                            value_col: str, title: str = "Chord Diagram") -> go.Figure:
        """
        Create chord diagram (simplified version using scatter plot).
        """
        # This is a simplified chord-like visualization
        # For full chord diagrams, consider using specialized libraries
        
        nodes = list(set(df[source_col].unique()) | set(df[target_col].unique()))
        
        # Create matrix
        matrix = pd.DataFrame(0, index=nodes, columns=nodes)
        for _, row in df.iterrows():
            matrix.loc[row[source_col], row[target_col]] = row[value_col]
        
        # Create heatmap as chord alternative
        fig = px.imshow(
            matrix,
            text_auto=True,
            aspect="equal",
            color_continuous_scale="Blues",
            title=title
        )
        
        fig.update_layout(height=700)
        return fig


class FunnelCharts:
    """Create funnel and pyramid charts."""
    
    @staticmethod
    def create_funnel(df: pd.DataFrame, stage_col: str, value_col: str,
                     title: str = "Funnel Chart") -> go.Figure:
        """
        Create funnel chart showing conversion stages.
        """
        stages = df[stage_col].tolist()
        values = df[value_col].tolist()
        
        fig = go.Figure(go.Funnel(
            y=stages,
            x=values,
            textinfo="value+percent initial",
            textposition="inside",
            opacity=0.65,
            marker=dict(
                color=["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#6A994E"],
                line=dict(width=2, color="white")
            ),
            connector=dict(line=dict(color="royalblue", dash="dot", width=3))
        ))
        
        fig.update_layout(
            title=title,
            showlegend=False,
            height=500
        )
        
        return fig
    
    @staticmethod
    def create_pyramid(df: pd.DataFrame, level_col: str, value_col: str,
                      title: str = "Pyramid Chart") -> go.Figure:
        """
        Create pyramid chart (inverted funnel).
        """
        levels = df[level_col].tolist()[::-1]  # Reverse for pyramid
        values = df[value_col].tolist()[::-1]
        
        fig = go.Figure(go.Funnel(
            y=levels,
            x=values,
            textinfo="value+percent initial",
            orientation='v',
            marker=dict(color=px.colors.sequential.Plasma_r)
        ))
        
        fig.update_layout(title=title, height=600)
        return fig
    
    @staticmethod
    def create_multi_funnel(categories: List[str], stages: List[str],
                           values_dict: Dict[str, List[int]],
                           title: str = "Multi-Category Funnel") -> go.Figure:
        """
        Create multi-category funnel chart.
        
        Args:
            categories: List of category names
            stages: List of stage names
            values_dict: Dict mapping category to list of values per stage
        """
        fig = go.Figure()
        
        colors = px.colors.qualitative.Set3[:len(categories)]
        
        for i, category in enumerate(categories):
            fig.add_trace(go.Funnel(
                name=category,
                y=stages,
                x=values_dict[category],
                textinfo="value+percent initial",
                marker=dict(color=colors[i])
            ))
        
        fig.update_layout(
            title=title,
            funnelmode="stack",
            height=500
        )
        
        return fig


class GeographicMaps:
    """Create geographic map visualizations."""
    
    @staticmethod
    def create_choropleth(df: pd.DataFrame, country_col: str, value_col: str,
                         title: str = "Geographic Distribution") -> go.Figure:
        """
        Create choropleth map by country.
        """
        fig = px.choropleth(
            df,
            locations=country_col,
            locationmode='country names',
            color=value_col,
            hover_name=country_col,
            color_continuous_scale='Viridis',
            title=title
        )
        
        fig.update_layout(height=600)
        return fig
    
    @staticmethod
    def create_bubble_map(df: pd.DataFrame, lat_col: str, lon_col: str,
                         size_col: str, color_col: Optional[str] = None,
                         text_col: Optional[str] = None,
                         title: str = "Bubble Map") -> go.Figure:
        """
        Create bubble map with sized markers.
        """
        fig = px.scatter_geo(
            df,
            lat=lat_col,
            lon=lon_col,
            size=size_col,
            color=color_col if color_col else size_col,
            hover_name=text_col if text_col else size_col,
            projection='natural earth',
            title=title
        )
        
        fig.update_layout(height=600)
        return fig
    
    @staticmethod
    def create_heatmap_map(df: pd.DataFrame, lat_col: str, lon_col: str,
                          value_col: str, title: str = "Density Heatmap") -> go.Figure:
        """
        Create density heatmap on geographic map.
        """
        fig = px.density_mapbox(
            df,
            lat=lat_col,
            lon=lon_col,
            z=value_col,
            radius=10,
            center=dict(lat=df[lat_col].mean(), lon=df[lon_col].mean()),
            zoom=3,
            mapbox_style="stamen-terrain",
            title=title
        )
        
        fig.update_layout(height=600)
        return fig


class AdvancedCharts:
    """Collection of other advanced chart types."""
    
    @staticmethod
    def create_gauge_chart(value: float, title: str, 
                          min_val: float = 0, max_val: float = 100,
                          threshold: Optional[float] = None) -> go.Figure:
        """
        Create gauge/progress chart.
        """
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=value,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': title},
            delta={'reference': threshold if threshold else max_val * 0.8},
            gauge={
                'axis': {'range': [min_val, max_val]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [min_val, max_val * 0.3], 'color': "lightgray"},
                    {'range': [max_val * 0.3, max_val * 0.7], 'color': "gray"},
                    {'range': [max_val * 0.7, max_val], 'color': "darkgray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': threshold if threshold else max_val * 0.8
                }
            }
        ))
        
        fig.update_layout(height=400)
        return fig
    
    @staticmethod
    def create_candlestick(df: pd.DataFrame, date_col: str, open_col: str,
                          high_col: str, low_col: str, close_col: str,
                          title: str = "Candlestick Chart") -> go.Figure:
        """
        Create candlestick chart for financial data.
        """
        fig = go.Figure(data=[go.Candlestick(
            x=df[date_col],
            open=df[open_col],
            high=df[high_col],
            low=df[low_col],
            close=df[close_col]
        )])
        
        fig.update_layout(
            title=title,
            yaxis_title='Price',
            xaxis_title='Date',
            height=600
        )
        
        return fig
    
    @staticmethod
    def create_sunburst(df: pd.DataFrame, path_cols: List[str], 
                       value_col: str, title: str = "Sunburst Chart") -> go.Figure:
        """
        Create sunburst chart for hierarchical data.
        """
        fig = px.sunburst(
            df,
            path=path_cols,
            values=value_col,
            title=title,
            color=value_col,
            color_continuous_scale='RdBu'
        )
        
        fig.update_layout(height=700)
        return fig
    
    @staticmethod
    def create_treemap(df: pd.DataFrame, path_cols: List[str],
                      value_col: str, title: str = "Treemap") -> go.Figure:
        """
        Create treemap chart.
        """
        fig = px.treemap(
            df,
            path=path_cols,
            values=value_col,
            title=title,
            color=value_col,
            color_continuous_scale='Blues'
        )
        
        fig.update_layout(height=700)
        return fig
    
    @staticmethod
    def create_parallel_coordinates(df: pd.DataFrame, dimensions: List[str],
                                   color_col: Optional[str] = None,
                                   title: str = "Parallel Coordinates") -> go.Figure:
        """
        Create parallel coordinates plot.
        """
        fig = px.parallel_coordinates(
            df,
            dimensions=dimensions,
            color=color_col,
            color_continuous_scale=px.colors.diverging.Tealrose,
            title=title
        )
        
        fig.update_layout(height=500)
        return fig
    
    @staticmethod
    def create_cohort_analysis(df: pd.DataFrame, date_col: str, 
                              user_id_col: str, action_col: str,
                              periods: int = 12,
                              title: str = "Cohort Analysis") -> go.Figure:
        """
        Create cohort retention analysis.
        """
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Get first action date for each user
        first_action = df.groupby(user_id_col)[date_col].min().reset_index()
        first_action.columns = [user_id_col, 'first_action']
        
        # Merge back
        df = df.merge(first_action, on=user_id_col)
        
        # Calculate period difference
        df['period_diff'] = (
            (df[date_col].dt.to_period('M') - df['first_action'].dt.to_period('M'))
            .apply(attrgetter('n'))
        )
        
        # Create cohort table
        cohort = df.groupby(['first_action', 'period_diff'])[user_id_col].nunique().reset_index()
        cohort_table = cohort.pivot(index='first_action', columns='period_diff', values=user_id_col)
        
        # Calculate retention rates
        cohort_sizes = cohort_table.iloc[:, 0]
        retention = cohort_table.divide(cohort_sizes, axis=0)
        
        # Create heatmap
        fig = px.imshow(
            retention,
            text_auto='.0%',
            aspect="auto",
            color_continuous_scale="Greens",
            title=title
        )
        
        fig.update_layout(height=600)
        return fig


# Import needed for cohort analysis
from operator import attrgetter


class VisualizationEngine:
    """Main engine for creating all advanced visualizations."""
    
    sankey = SankeyDiagram()
    heatmap = AdvancedHeatmaps()
    network = NetworkGraph()
    funnel = FunnelCharts()
    maps = GeographicMaps()
    charts = AdvancedCharts()
    
    @classmethod
    def get_available_chart_types(cls) -> Dict[str, List[str]]:
        """Get list of available chart types."""
        return {
            "Flow & Relationships": [
                "Sankey Diagram",
                "Customer Journey",
                "Network Graph",
                "Chord Diagram"
            ],
            "Heatmaps": [
                "Correlation Heatmap",
                "Calendar Heatmap",
                "Clustered Heatmap"
            ],
            "Funnels": [
                "Funnel Chart",
                "Pyramid Chart",
                "Multi-Category Funnel"
            ],
            "Geographic": [
                "Choropleth Map",
                "Bubble Map",
                "Density Heatmap"
            ],
            "Other": [
                "Gauge Chart",
                "Candlestick Chart",
                "Sunburst Chart",
                "Treemap",
                "Parallel Coordinates",
                "Cohort Analysis"
            ]
        }
    
    @classmethod
    def create_chart(cls, chart_type: str, df: pd.DataFrame, **kwargs) -> go.Figure:
        """
        Factory method to create any chart type.
        
        Args:
            chart_type: Type of chart to create
            df: Input DataFrame
            **kwargs: Additional arguments specific to chart type
        """
        chart_methods = {
            # Flow
            "sankey": cls.sankey.create_flow_diagram,
            "customer_journey": cls.sankey.create_customer_journey,
            "network": cls.network.create_network,
            "chord": cls.network.create_chord_diagram,
            
            # Heatmaps
            "correlation_heatmap": cls.heatmap.create_correlation_heatmap,
            "calendar_heatmap": cls.heatmap.create_calendar_heatmap,
            "clustermap": cls.heatmap.create_clustermap,
            
            # Funnels
            "funnel": cls.funnel.create_funnel,
            "pyramid": cls.funnel.create_pyramid,
            "multi_funnel": cls.funnel.create_multi_funnel,
            
            # Maps
            "choropleth": cls.maps.create_choropleth,
            "bubble_map": cls.maps.create_bubble_map,
            "density_map": cls.maps.create_heatmap_map,
            
            # Other
            "gauge": cls.charts.create_gauge_chart,
            "candlestick": cls.charts.create_candlestick,
            "sunburst": cls.charts.create_sunburst,
            "treemap": cls.charts.create_treemap,
            "parallel_coordinates": cls.charts.create_parallel_coordinates,
            "cohort": cls.charts.create_cohort_analysis
        }
        
        method = chart_methods.get(chart_type.lower().replace(" ", "_"))
        if not method:
            raise ValueError(f"Unknown chart type: {chart_type}")
        
        return method(df, **kwargs)


# Global instance
viz_engine = VisualizationEngine()

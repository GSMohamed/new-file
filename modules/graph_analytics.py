"""
Graph Analytics Module
Correlation network analysis, community detection, and centrality metrics.
Builds a graph from column correlations or categorical relationships.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import streamlit as st

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False


@dataclass
class GraphNode:
    """A node in the graph."""
    name: str
    degree: int = 0
    centrality: float = 0
    community: int = 0
    node_type: str = "column"


@dataclass
class GraphEdge:
    """An edge in the graph."""
    source: str
    target: str
    weight: float
    edge_type: str = "correlation"


@dataclass
class GraphAnalysisResult:
    """Result of graph analysis."""
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    n_nodes: int
    n_edges: int
    density: float
    n_communities: int
    centrality_ranking: List[Tuple[str, float]]
    graph_metrics: Dict[str, float]


class GraphAnalyticsEngine:
    """Builds and analyzes graphs from tabular data."""

    def build_correlation_graph(self, df: pd.DataFrame,
                                 threshold: float = 0.3,
                                 method: str = "pearson") -> GraphAnalysisResult:
        """Build a graph from column correlations."""
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(num_cols) < 2:
            raise ValueError("Need at least 2 numeric columns.")

        corr = df[num_cols].corr(method=method)

        edges = []
        for i in range(len(num_cols)):
            for j in range(i + 1, len(num_cols)):
                c = abs(corr.iloc[i, j])
                if c >= threshold and not np.isnan(c):
                    edges.append(GraphEdge(
                        source=num_cols[i],
                        target=num_cols[j],
                        weight=round(float(c), 4),
                        edge_type="correlation",
                    ))

        nodes, metrics = self._analyze_graph(num_cols, edges)

        return GraphAnalysisResult(
            nodes=nodes,
            edges=edges,
            n_nodes=len(nodes),
            n_edges=len(edges),
            density=metrics.get("density", 0),
            n_communities=metrics.get("n_communities", 1),
            centrality_ranking=[(n.name, n.centrality) for n in sorted(nodes, key=lambda x: x.centrality, reverse=True)],
            graph_metrics=metrics,
        )

    def build_categorical_graph(self, df: pd.DataFrame, col1: str, col2: str,
                                  min_count: int = 2) -> GraphAnalysisResult:
        """Build a bipartite graph from categorical co-occurrence."""
        pairs = df.groupby([col1, col2]).size().reset_index(name="count")
        pairs = pairs[pairs["count"] >= min_count]

        all_nodes = list(set(pairs[col1].unique()) | set(pairs[col2].unique()))

        edges = []
        for _, row in pairs.iterrows():
            edges.append(GraphEdge(
                source=str(row[col1]),
                target=str(row[col2]),
                weight=float(row["count"]),
                edge_type="co_occurrence",
            ))

        nodes, metrics = self._analyze_graph(all_nodes, edges)

        return GraphAnalysisResult(
            nodes=nodes,
            edges=edges,
            n_nodes=len(nodes),
            n_edges=len(edges),
            density=metrics.get("density", 0),
            n_communities=metrics.get("n_communities", 1),
            centrality_ranking=[(n.name, n.centrality) for n in sorted(nodes, key=lambda x: x.centrality, reverse=True)],
            graph_metrics=metrics,
        )

    def _analyze_graph(self, node_names, edges):
        """Analyze graph using networkx or fallback."""
        nodes = [GraphNode(name=str(n)) for n in node_names]
        node_map = {str(n): node for n, node in zip(node_names, nodes)}
        metrics = {}

        if HAS_NETWORKX and edges:
            G = nx.Graph()
            for n in node_names:
                G.add_node(str(n))
            for e in edges:
                G.add_edge(e.source, e.target, weight=e.weight)

            try:
                centrality = nx.degree_centrality(G)
                for name, c in centrality.items():
                    if name in node_map:
                        node_map[name].centrality = round(c, 4)
            except Exception:
                pass

            for name, deg in G.degree():
                if name in node_map:
                    node_map[name].degree = deg

            try:
                communities = nx.community.greedy_modularity_communities(G)
                for i, comm in enumerate(communities):
                    for name in comm:
                        if name in node_map:
                            node_map[name].community = i
                metrics["n_communities"] = len(communities)
            except Exception:
                metrics["n_communities"] = 1

            metrics["density"] = round(nx.density(G), 4)
            try:
                metrics["avg_clustering"] = round(nx.average_clustering(G, weight="weight"), 4)
            except Exception:
                metrics["avg_clustering"] = 0
            try:
                if nx.is_connected(G):
                    metrics["diameter"] = nx.diameter(G)
                    metrics["avg_path_length"] = round(nx.average_shortest_path_length(G), 4)
            except Exception:
                pass

            metrics["n_connected_components"] = nx.number_connected_components(G)
        else:
            degree_count = {}
            for e in edges:
                degree_count[e.source] = degree_count.get(e.source, 0) + 1
                degree_count[e.target] = degree_count.get(e.target, 0) + 1
            for name, deg in degree_count.items():
                if name in node_map:
                    node_map[name].degree = deg
                    node_map[name].centrality = deg / max(1, len(node_names) - 1)

            n = len(node_names)
            max_edges = n * (n - 1) / 2
            metrics["density"] = round(len(edges) / max_edges, 4) if max_edges > 0 else 0
            metrics["n_communities"] = 1

        return nodes, metrics


def render_graph_analytics_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Graph Analytics Streamlit UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(168,85,247,0.12),rgba(59,130,246,0.08));
                border:1px solid rgba(168,85,247,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#a855f7;">🔗 Graph Analytics</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Correlation networks, community detection, and centrality analysis.
        </p>
    </div>
    """, unsafe_allow_html=True)

    graph_type = st.radio("Graph Type", ["Correlation Network", "Categorical Co-occurrence"],
                           horizontal=True, key="ga_type")

    engine = GraphAnalyticsEngine()

    if graph_type == "Correlation Network":
        col1, col2 = st.columns(2)
        with col1:
            threshold = st.slider("Correlation Threshold", 0.0, 1.0, 0.3, 0.05, key="ga_thresh")
        with col2:
            method = st.selectbox("Method", ["pearson", "spearman", "kendall"], key="ga_method")

        if st.button("Build Correlation Graph", key="ga_corr_run", use_container_width=True):
            with st.spinner("Building graph..."):
                try:
                    result = engine.build_correlation_graph(df, threshold=threshold, method=method)
                    st.session_state["ga_result"] = result
                except Exception as e:
                    st.error(f"Error: {e}")
                    return
    else:
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        if len(cat_cols) < 2:
            st.warning("Need at least 2 categorical columns.")
            return

        col1, col2 = st.columns(2)
        with col1:
            c1 = st.selectbox("Column 1", cat_cols, key="ga_cat1")
        with col2:
            c2 = st.selectbox("Column 2", [c for c in cat_cols if c != c1] or cat_cols, key="ga_cat2")

        if st.button("Build Co-occurrence Graph", key="ga_cat_run", use_container_width=True):
            with st.spinner("Building graph..."):
                try:
                    result = engine.build_categorical_graph(df, c1, c2)
                    st.session_state["ga_result"] = result
                except Exception as e:
                    st.error(f"Error: {e}")
                    return

    result = st.session_state.get("ga_result")
    if result is None:
        st.info("Configure and click Build.")
        return

    res_tabs = st.tabs(["Overview", "Network Viz", "Centrality", "Details"])

    with res_tabs[0]:
        _render_graph_overview(result)
    with res_tabs[1]:
        _render_network_viz(result)
    with res_tabs[2]:
        _render_centrality(result)
    with res_tabs[3]:
        _render_graph_details(result)


def _render_graph_overview(result):
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Nodes", result.n_nodes)
    c2.metric("Edges", result.n_edges)
    c3.metric("Density", f"{result.density:.3f}")
    c4.metric("Communities", result.n_communities)
    c5.metric("Avg Clustering", f"{result.graph_metrics.get('avg_clustering', 0):.3f}")


def _render_network_viz(result):
    st.subheader("Network Visualization")
    if not result.edges:
        st.info("No edges to display.")
        return

    nodes_dict = {n.name: n for n in result.nodes}
    node_names = [n.name for n in result.nodes]
    n = len(node_names)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
    pos = {name: (np.cos(a), np.sin(a)) for name, a in zip(node_names, angles)}

    if HAS_NETWORKX and result.edges:
        G = nx.Graph()
        for name in node_names:
            G.add_node(name)
        for e in result.edges:
            G.add_edge(e.source, e.target, weight=e.weight)
        try:
            pos = nx.spring_layout(G, k=2.0 / np.sqrt(n), seed=42)
        except Exception:
            pass

    fig = go.Figure()
    for e in result.edges:
        x0, y0 = pos.get(e.source, (0, 0))
        x1, y1 = pos.get(e.target, (0, 0))
        fig.add_trace(go.Scatter(
            x=[x0, x1, None], y=[y0, y1, None],
            mode="lines",
            line=dict(width=max(0.5, e.weight * 3), color="rgba(99,102,241,0.4)"),
            showlegend=False,
        ))

    community_colors = px.colors.qualitative.Set2
    for node in result.nodes:
        x, y = pos.get(node.name, (0, 0))
        color = community_colors[node.community % len(community_colors)]
        size = max(10, node.degree * 3 + 8)
        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode="markers+text",
            marker=dict(size=size, color=color, line=dict(width=1, color="white")),
            text=[node.name], textposition="top center",
            textfont=dict(size=9, color="#e2e8f0"),
            showlegend=False,
            hovertext=f"{node.name}<br>Degree: {node.degree}<br>Centrality: {node.centrality:.3f}<br>Community: {node.community}",
        ))

    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=550, margin=dict(l=20, r=20, t=20, b=20),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_centrality(result):
    st.subheader("Centrality Ranking")
    if not result.centrality_ranking:
        st.info("No centrality data.")
        return
    df_c = pd.DataFrame(result.centrality_ranking, columns=["Node", "Centrality"])
    df_c = df_c.sort_values("Centrality", ascending=True)
    fig = px.bar(df_c, y="Node", x="Centrality", orientation="h",
                 template="plotly_dark", color="Centrality",
                 color_continuous_scale=["#1a2340", "#a855f7"])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=max(300, len(df_c) * 28),
                      margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)


def _render_graph_details(result):
    st.subheader("Nodes")
    data = [{"Name": n.name, "Degree": n.degree, "Centrality": f"{n.centrality:.4f}",
             "Community": n.community} for n in result.nodes]
    st.dataframe(pd.DataFrame(data).sort_values("Degree", ascending=False),
                 use_container_width=True, hide_index=True)

    st.subheader("Edges")
    data = [{"Source": e.source, "Target": e.target, "Weight": f"{e.weight:.4f}",
             "Type": e.edge_type} for e in result.edges]
    st.dataframe(pd.DataFrame(data).sort_values("Weight", ascending=False),
                 use_container_width=True, hide_index=True)

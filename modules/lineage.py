"""
Data Lineage & Catalog System Module
Provides data lineage tracking and data catalog functionality
"""
import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict
import networkx as nx


class LineageOperation(Enum):
    """Types of data lineage operations."""
    SOURCE = "source"
    TRANSFORM = "transform"
    JOIN = "join"
    FILTER = "filter"
    AGGREGATE = "aggregate"
    EXPORT = "export"
    CLEAN = "clean"
    ENRICH = "enrich"


@dataclass
class DataAsset:
    """Represents a data asset in the catalog."""
    id: str
    name: str
    type: str  # 'table', 'column', 'file', 'report'
    source: str
    owner: str
    created_at: datetime
    updated_at: datetime
    schema: Dict[str, str]
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    description: str = ""
    sensitivity_level: str = "low"  # low, medium, high


@dataclass
class LineageNode:
    """Node in the lineage graph."""
    asset_id: str
    operation: LineageOperation
    timestamp: datetime
    parameters: Dict[str, Any] = field(default_factory=dict)
    user_id: Optional[str] = None
    session_id: Optional[str] = None


@dataclass
class LineageEdge:
    """Edge connecting nodes in lineage graph."""
    source_id: str
    target_id: str
    operation: LineageOperation
    timestamp: datetime
    confidence: float = 1.0  # 0-1, how certain is this relationship


class LineageTracker:
    """Track data lineage across the platform."""
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self.nodes: Dict[str, LineageNode] = {}
        self.edges: List[LineageEdge] = []
        self.asset_registry: Dict[str, DataAsset] = {}
    
    def register_asset(self, asset: DataAsset):
        """Register a new data asset."""
        self.asset_registry[asset.id] = asset
        self.graph.add_node(asset.id, asset=asset)
    
    def record_transformation(self, source_ids: List[str], target_id: str,
                           operation: LineageOperation,
                           parameters: Dict[str, Any] = None,
                           user_id: str = None):
        """Record a data transformation in lineage."""
        timestamp = datetime.now()
        
        # Create target node
        target_node = LineageNode(
            asset_id=target_id,
            operation=operation,
            timestamp=timestamp,
            parameters=parameters or {},
            user_id=user_id
        )
        self.nodes[target_id] = target_node
        
        # Create edges from sources to target
        for source_id in source_ids:
            edge = LineageEdge(
                source_id=source_id,
                target_id=target_id,
                operation=operation,
                timestamp=timestamp
            )
            self.edges.append(edge)
            self.graph.add_edge(source_id, target_id, 
                              operation=operation.value,
                              timestamp=timestamp)
    
    def get_upstream(self, asset_id: str, max_depth: int = 5) -> List[Dict]:
        """Get upstream lineage (ancestors)."""
        if asset_id not in self.graph:
            return []
        
        upstream = []
        visited = set()
        
        def traverse(node_id: str, depth: int):
            if depth > max_depth or node_id in visited:
                return
            
            visited.add(node_id)
            
            for predecessor in self.graph.predecessors(node_id):
                asset = self.asset_registry.get(predecessor)
                edge_data = self.graph.get_edge_data(predecessor, node_id)
                
                upstream.append({
                    'asset_id': predecessor,
                    'asset_name': asset.name if asset else 'Unknown',
                    'operation': edge_data.get('operation', 'unknown'),
                    'depth': depth
                })
                
                traverse(predecessor, depth + 1)
        
        traverse(asset_id, 1)
        return upstream
    
    def get_downstream(self, asset_id: str, max_depth: int = 5) -> List[Dict]:
        """Get downstream lineage (descendants)."""
        if asset_id not in self.graph:
            return []
        
        downstream = []
        visited = set()
        
        def traverse(node_id: str, depth: int):
            if depth > max_depth or node_id in visited:
                return
            
            visited.add(node_id)
            
            for successor in self.graph.successors(node_id):
                asset = self.asset_registry.get(successor)
                edge_data = self.graph.get_edge_data(node_id, successor)
                
                downstream.append({
                    'asset_id': successor,
                    'asset_name': asset.name if asset else 'Unknown',
                    'operation': edge_data.get('operation', 'unknown'),
                    'depth': depth
                })
                
                traverse(successor, depth + 1)
        
        traverse(asset_id, 1)
        return downstream
    
    def get_impact_analysis(self, asset_id: str) -> Dict[str, Any]:
        """Analyze impact of changing an asset."""
        downstream = self.get_downstream(asset_id, max_depth=10)
        
        # Group by depth
        by_depth = defaultdict(list)
        for item in downstream:
            by_depth[item['depth']].append(item)
        
        # Get unique affected assets
        affected_assets = set(item['asset_id'] for item in downstream)
        
        return {
            'asset_id': asset_id,
            'total_impact': len(affected_assets),
            'by_depth': dict(by_depth),
            'critical_paths': self._find_critical_paths(asset_id)
        }
    
    def _find_critical_paths(self, asset_id: str) -> List[List[str]]:
        """Find critical dependency paths."""
        try:
            # Find all simple paths from asset to leaves
            leaves = [n for n in self.graph.nodes() if self.graph.out_degree(n) == 0]
            paths = []
            
            for leaf in leaves:
                try:
                    path = nx.shortest_path(self.graph, asset_id, leaf)
                    paths.append(path)
                except nx.NetworkXNoPath:
                    continue
            
            return paths
        except:
            return []
    
    def export_lineage(self, format: str = 'json') -> str:
        """Export lineage graph to various formats."""
        if format == 'json':
            data = {
                'assets': {k: asdict(v) for k, v in self.asset_registry.items()},
                'nodes': {k: asdict(v) for k, v in self.nodes.items()},
                'edges': [asdict(e) for e in self.edges]
            }
            return json.dumps(data, default=str, indent=2)
        
        elif format == 'dot':
            # Graphviz DOT format
            dot_lines = ['digraph Lineage {']
            
            for node_id, node in self.nodes.items():
                asset = self.asset_registry.get(node_id)
                label = asset.name if asset else node_id
                dot_lines.append(f'    "{node_id}" [label="{label}"];')
            
            for edge in self.edges:
                dot_lines.append(f'    "{edge.source_id}" -> "{edge.target_id}" '
                               f'[label="{edge.operation.value}"];')
            
            dot_lines.append('}')
            return '\n'.join(dot_lines)
        
        return ""


class DataCatalog:
    """Data catalog for discovery and metadata management."""
    
    def __init__(self):
        self.assets: Dict[str, DataAsset] = {}
        self.search_index: Dict[str, Set[str]] = defaultdict(set)
        self.domain_categories: Dict[str, List[str]] = {}
    
    def register_asset(self, asset: DataAsset):
        """Register asset in catalog."""
        self.assets[asset.id] = asset
        
        # Update search index
        self._index_asset(asset)
    
    def _index_asset(self, asset: DataAsset):
        """Add asset to search index."""
        # Index by name
        for word in asset.name.lower().split():
            self.search_index[word].add(asset.id)
        
        # Index by tags
        for tag in asset.tags:
            self.search_index[tag.lower()].add(asset.id)
        
        # Index by schema columns
        for column in asset.schema.keys():
            self.search_index[column.lower()].add(asset.id)
    
    def search(self, query: str, filters: Optional[Dict] = None) -> List[DataAsset]:
        """Search catalog with query and filters."""
        query_terms = query.lower().split()
        
        # Find matching assets
        matching_ids = None
        for term in query_terms:
            term_matches = self.search_index.get(term, set())
            if matching_ids is None:
                matching_ids = term_matches
            else:
                matching_ids = matching_ids.intersection(term_matches)
        
        if matching_ids is None:
            return []
        
        results = [self.assets[aid] for aid in matching_ids]
        
        # Apply filters
        if filters:
            if 'type' in filters:
                results = [r for r in results if r.type == filters['type']]
            if 'owner' in filters:
                results = [r for r in results if r.owner == filters['owner']]
            if 'tags' in filters:
                results = [r for r in results if any(t in r.tags for t in filters['tags'])]
        
        return results
    
    def get_data_dictionary(self, asset_id: str) -> Dict[str, Any]:
        """Get comprehensive data dictionary for an asset."""
        asset = self.assets.get(asset_id)
        if not asset:
            return {}
        
        return {
            'asset': asdict(asset),
            'statistics': asset.metadata.get('statistics', {}),
            'sample_data': asset.metadata.get('sample', []),
            'quality_score': asset.metadata.get('quality_score', None),
            'relationships': {
                'upstream': [],  # Would populate from lineage
                'downstream': []
            }
        }
    
    def get_domain_overview(self) -> Dict[str, Any]:
        """Get overview of data domains."""
        overview = defaultdict(lambda: {
            'count': 0,
            'assets': [],
            'owners': set(),
            'tags': set()
        })
        
        for asset in self.assets.values():
            domain = self._classify_domain(asset)
            overview[domain]['count'] += 1
            overview[domain]['assets'].append(asset.name)
            overview[domain]['owners'].add(asset.owner)
            overview[domain]['tags'].update(asset.tags)
        
        return dict(overview)
    
    def _classify_domain(self, asset: DataAsset) -> str:
        """Classify asset into domain."""
        name_lower = asset.name.lower()
        tags_lower = [t.lower() for t in asset.tags]
        
        if any(k in name_lower or k in tags_lower for k in ['sales', 'revenue', 'order']):
            return 'Sales'
        elif any(k in name_lower or k in tags_lower for k in ['customer', 'user', 'client']):
            return 'Customer'
        elif any(k in name_lower or k in tags_lower for k in ['product', 'item', 'sku']):
            return 'Product'
        elif any(k in name_lower or k in tags_lower for k in ['finance', 'account', 'transaction']):
            return 'Finance'
        elif any(k in name_lower or k in tags_lower for k in ['marketing', 'campaign', 'ad']):
            return 'Marketing'
        else:
            return 'Other'
    
    def suggest_tags(self, asset_id: str) -> List[str]:
        """Suggest tags based on asset characteristics."""
        asset = self.assets.get(asset_id)
        if not asset:
            return []
        
        suggestions = []
        
        # Based on name
        name_lower = asset.name.lower()
        if 'sales' in name_lower:
            suggestions.append('sales')
        if 'customer' in name_lower:
            suggestions.append('customer')
        if '2024' in name_lower or '2023' in name_lower:
            suggestions.append('time-series')
        
        # Based on schema
        for col in asset.schema.keys():
            col_lower = col.lower()
            if 'date' in col_lower or 'time' in col_lower:
                suggestions.append('temporal')
            if 'amount' in col_lower or 'price' in col_lower or 'cost' in col_lower:
                suggestions.append('financial')
        
        # Remove existing tags
        suggestions = [s for s in suggestions if s not in asset.tags]
        
        return list(set(suggestions))


class MetadataScanner:
    """Automated metadata scanning and profiling."""
    
    def __init__(self):
        self.scanners = {}
    
    def scan_dataset(self, df, dataset_id: str, name: str,
                      owner: str = 'system') -> DataAsset:
        """Scan a DataFrame and create DataAsset."""
        # Infer schema
        schema = {}
        for col in df.columns:
            schema[col] = str(df[col].dtype)
        
        # Calculate statistics
        stats = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            stats[col] = {
                'mean': float(df[col].mean()),
                'std': float(df[col].std()),
                'min': float(df[col].min()),
                'max': float(df[col].max()),
                'null_pct': float(df[col].isnull().sum() / len(df) * 100)
            }
        
        # Get sample
        sample = df.head(5).to_dict('records')
        
        asset = DataAsset(
            id=dataset_id,
            name=name,
            type='table',
            source='upload',
            owner=owner,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            schema=schema,
            metadata={
                'row_count': len(df),
                'column_count': len(df.columns),
                'statistics': stats,
                'sample': sample
            },
            tags=[]
        )
        
        return asset
    
    def auto_classify_sensitivity(self, df: pd.DataFrame) -> Dict[str, str]:
        """Auto-classify columns by sensitivity level."""
        sensitivity = {}
        
        # Patterns for sensitive data
        pii_patterns = {
            'email': r'email|e-mail',
            'phone': r'phone|mobile|tel',
            'ssn': r'ssn|social.security',
            'credit_card': r'credit|card|cc',
            'address': r'address|street|city',
            'name': r'first.?name|last.?name|full.?name'
        }
        
        for col in df.columns:
            col_lower = col.lower()
            
            # Check for PII
            for pii_type, pattern in pii_patterns.items():
                if re.search(pattern, col_lower):
                    sensitivity[col] = 'high'
                    break
            else:
                # Check for financial data
                if any(f in col_lower for f in ['salary', 'income', 'revenue', 'amount']):
                    sensitivity[col] = 'medium'
                else:
                    sensitivity[col] = 'low'
        
        return sensitivity


# Global instances
lineage_tracker = LineageTracker()
data_catalog = DataCatalog()
metadata_scanner = MetadataScanner()

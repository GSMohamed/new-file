"""
Knowledge Graph Builder Module
Entity extraction, relationship mapping, and semantic layer building
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
from enum import Enum
import re
import networkx as nx


class EntityType(Enum):
    """Types of entities."""
    PERSON = "person"
    ORGANIZATION = "organization"
    PRODUCT = "product"
    LOCATION = "location"
    EVENT = "event"
    CONCEPT = "concept"
    METRIC = "metric"
    TIME = "time"
    UNKNOWN = "unknown"


class RelationshipType(Enum):
    """Types of relationships."""
    BELONGS_TO = "belongs_to"
    LOCATED_IN = "located_in"
    OWNED_BY = "owned_by"
    RELATED_TO = "related_to"
    PART_OF = "part_of"
    CAUSES = "causes"
    DEPENDS_ON = "depends_on"
    MEASURED_BY = "measured_by"
    OCCURS_AT = "occurs_at"


@dataclass
class Entity:
    """Knowledge graph entity."""
    entity_id: str
    name: str
    entity_type: EntityType
    properties: Dict[str, Any]
    source_column: str
    source_dataset: str
    confidence: float
    occurrences: int = 1
    first_seen: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)


@dataclass
class Relationship:
    """Relationship between entities."""
    relationship_id: str
    source_entity: str
    target_entity: str
    relationship_type: RelationshipType
    strength: float
    confidence: float
    evidence: List[Dict]
    properties: Dict[str, Any]
    detected_at: datetime = field(default_factory=datetime.now)


@dataclass
class SemanticLayer:
    """Semantic layer definition."""
    layer_id: str
    name: str
    description: str
    concepts: Dict[str, Dict]
    mappings: Dict[str, str]  # technical -> business
    formulas: Dict[str, str]  # calculated fields
    created_at: datetime = field(default_factory=datetime.now)


class EntityExtractor:
    """Extract entities from data."""
    
    def __init__(self):
        self.entity_patterns = {
            EntityType.PERSON: {
                'patterns': [
                    r'\b[A-Z][a-z]+ [A-Z][a-z]+\b',  # First Last
                    r'\b(Mr|Mrs|Ms|Dr|Prof)\.? [A-Z][a-z]+\b'
                ],
                'keywords': ['name', 'customer', 'employee', 'user', 'contact']
            },
            EntityType.ORGANIZATION: {
                'patterns': [
                    r'\b[A-Z][a-z]+ (Inc|Corp|Ltd|LLC|GmbH|Company)\b',
                    r'\b[A-Z]{2,}\b'  # Acronyms
                ],
                'keywords': ['company', 'organization', 'vendor', 'supplier', 'client']
            },
            EntityType.LOCATION: {
                'patterns': [
                    r'\b[A-Z][a-z]+, [A-Z]{2}\b',  # City, State
                    r'\b[A-Z][a-z]+ (Street|Ave|Road|Blvd)\b'
                ],
                'keywords': ['city', 'country', 'address', 'location', 'region', 'zip']
            },
            EntityType.PRODUCT: {
                'patterns': [
                    r'\b[A-Z]{2,}[0-9]+\b',  # Product codes
                    r'\b[A-Z][a-z]+-[0-9]+\b'
                ],
                'keywords': ['product', 'item', 'sku', 'model', 'brand']
            }
        }
        
        self.extracted_entities: Dict[str, Entity] = {}
        self.entity_index: Dict[EntityType, List[str]] = defaultdict(list)
    
    def extract_from_column(self, df: pd.DataFrame,
                           column: str,
                           dataset_id: str) -> List[Entity]:
        """Extract entities from a column."""
        entities = []
        col_lower = column.lower()
        col_data = df[column]
        
        # Determine entity type based on column name
        inferred_type = self._infer_entity_type(col_lower)
        
        if col_data.dtype == 'object':
            # Extract from text data
            for value in col_data.dropna().unique()[:100]:  # Sample first 100
                value_str = str(value)
                
                # Check patterns
                for entity_type, config in self.entity_patterns.items():
                    if entity_type == inferred_type or inferred_type == EntityType.UNKNOWN:
                        for pattern in config['patterns']:
                            if re.search(pattern, value_str):
                                entity = self._create_or_update_entity(
                                    value_str, entity_type, column, dataset_id
                                )
                                entities.append(entity)
                                break
        
        elif col_data.dtype in ['int64', 'float64']:
            # Extract metrics
            if inferred_type == EntityType.METRIC:
                entity = Entity(
                    entity_id=f"metric_{column}_{dataset_id}",
                    name=column,
                    entity_type=EntityType.METRIC,
                    properties={
                        'min': float(col_data.min()),
                        'max': float(col_data.max()),
                        'mean': float(col_data.mean())
                    },
                    source_column=column,
                    source_dataset=dataset_id,
                    confidence=0.8
                )
                entities.append(entity)
                self.extracted_entities[entity.entity_id] = entity
        
        return entities
    
    def _infer_entity_type(self, column_name: str) -> EntityType:
        """Infer entity type from column name."""
        for entity_type, config in self.entity_patterns.items():
            if any(kw in column_name for kw in config['keywords']):
                return entity_type
        
        # Check for ID patterns
        if any(term in column_name for term in ['id', 'key', 'code']):
            return EntityType.CONCEPT
        
        # Check for date/time patterns
        if any(term in column_name for term in ['date', 'time', 'timestamp']):
            return EntityType.TIME
        
        return EntityType.UNKNOWN
    
    def _create_or_update_entity(self, name: str,
                                entity_type: EntityType,
                                column: str,
                                dataset_id: str) -> Entity:
        """Create new entity or update existing."""
        entity_id = f"{entity_type.value}_{name.replace(' ', '_').lower()}_{dataset_id}"
        
        if entity_id in self.extracted_entities:
            entity = self.extracted_entities[entity_id]
            entity.occurrences += 1
            entity.last_seen = datetime.now()
            return entity
        
        entity = Entity(
            entity_id=entity_id,
            name=name,
            entity_type=entity_type,
            properties={'extracted_from': column},
            source_column=column,
            source_dataset=dataset_id,
            confidence=0.7
        )
        
        self.extracted_entities[entity_id] = entity
        self.entity_index[entity_type].append(entity_id)
        
        return entity
    
    def get_entities_by_type(self, entity_type: EntityType) -> List[Entity]:
        """Get all entities of a specific type."""
        entity_ids = self.entity_index.get(entity_type, [])
        return [self.extracted_entities[eid] for eid in entity_ids if eid in self.extracted_entities]
    
    def find_similar_entities(self, name: str,
                             entity_type: EntityType = None) -> List[Entity]:
        """Find entities similar to given name."""
        candidates = []
        
        search_space = self.entity_index.get(entity_type, []) if entity_type else list(self.extracted_entities.keys())
        
        for entity_id in search_space:
            entity = self.extracted_entities.get(entity_id)
            if entity:
                # Simple string similarity
                similarity = self._string_similarity(name.lower(), entity.name.lower())
                if similarity > 0.6:
                    candidates.append((entity, similarity))
        
        # Sort by similarity
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        return [e for e, _ in candidates[:5]]
    
    def _string_similarity(self, s1: str, s2: str) -> float:
        """Calculate string similarity."""
        if s1 == s2:
            return 1.0
        
        # Simple Jaccard similarity
        set1 = set(s1.split())
        set2 = set(s2.split())
        
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0


class RelationshipMapper:
    """Map relationships between entities."""
    
    def __init__(self, entity_extractor: EntityExtractor):
        self.entity_extractor = entity_extractor
        self.relationships: Dict[str, Relationship] = {}
        self.relationship_graph = nx.DiGraph()
    
    def discover_relationships(self, df: pd.DataFrame,
                              dataset_id: str) -> List[Relationship]:
        """Discover relationships in data."""
        relationships = []
        
        # 1. Co-occurrence relationships
        relationships.extend(self._find_cooccurrence_relationships(df, dataset_id))
        
        # 2. Hierarchical relationships
        relationships.extend(self._find_hierarchical_relationships(df, dataset_id))
        
        # 3. Temporal relationships
        relationships.extend(self._find_temporal_relationships(df, dataset_id))
        
        # 4. Semantic relationships
        relationships.extend(self._find_semantic_relationships(dataset_id))
        
        return relationships
    
    def _find_cooccurrence_relationships(self, df: pd.DataFrame,
                                        dataset_id: str) -> List[Relationship]:
        """Find relationships based on co-occurrence in same row."""
        relationships = []
        
        # Get entities per row
        for idx, row in df.head(100).iterrows():  # Sample
            row_entities = []
            
            for col in df.columns:
                value = str(row[col])
                # Find matching entities
                for entity_id, entity in self.entity_extractor.extracted_entities.items():
                    if entity.source_dataset == dataset_id and entity.name in value:
                        row_entities.append(entity)
            
            # Create relationships between co-occurring entities
            for i, entity1 in enumerate(row_entities):
                for entity2 in row_entities[i+1:]:
                    if entity1.entity_id != entity2.entity_id:
                        rel = self._create_relationship(
                            entity1, entity2,
                            RelationshipType.RELATED_TO,
                            0.6,
                            {'type': 'cooccurrence', 'row_index': idx}
                        )
                        relationships.append(rel)
        
        return relationships
    
    def _find_hierarchical_relationships(self, df: pd.DataFrame,
                                      dataset_id: str) -> List[Relationship]:
        """Find hierarchical relationships."""
        relationships = []
        
        # Check for columns that might represent hierarchy
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        for i, col1 in enumerate(categorical_cols):
            for col2 in categorical_cols[i+1:]:
                # Check if col2 is more granular than col1
                unique1 = df[col1].nunique()
                unique2 = df[col2].nunique()
                
                if unique2 > unique1 and unique1 > 1:
                    # Check consistency
                    consistency = df.groupby(col1)[col2].nunique()
                    if consistency.mean() > 1 and consistency.mean() < unique2 / unique1 * 2:
                        # Likely hierarchical
                        rel = Relationship(
                            relationship_id=f"hier_{col1}_{col2}_{dataset_id}",
                            source_entity=col2,
                            target_entity=col1,
                            relationship_type=RelationshipType.PART_OF,
                            strength=0.7,
                            confidence=0.75,
                            evidence=[{'consistency': consistency.mean()}],
                            properties={'hierarchy_level': 'child_to_parent'}
                        )
                        relationships.append(rel)
                        self.relationships[rel.relationship_id] = rel
        
        return relationships
    
    def _find_temporal_relationships(self, df: pd.DataFrame,
                                   dataset_id: str) -> List[Relationship]:
        """Find temporal relationships."""
        relationships = []
        
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        
        for date_col in datetime_cols:
            for other_col in df.columns:
                if other_col != date_col:
                    # Check if other_col is derived from date
                    other_lower = other_col.lower()
                    if any(term in other_lower for term in ['year', 'month', 'day', 'quarter']):
                        rel = Relationship(
                            relationship_id=f"temp_{date_col}_{other_col}_{dataset_id}",
                            source_entity=other_col,
                            target_entity=date_col,
                            relationship_type=RelationshipType.OCCURS_AT,
                            strength=0.9,
                            confidence=0.9,
                            evidence=[{'derived': True}],
                            properties={'temporal_granularity': other_lower}
                        )
                        relationships.append(rel)
        
        return relationships
    
    def _find_semantic_relationships(self, dataset_id: str) -> List[Relationship]:
        """Find semantic relationships based on entity types."""
        relationships = []
        
        # Person belongs to Organization
        persons = self.entity_extractor.get_entities_by_type(EntityType.PERSON)
        organizations = self.entity_extractor.get_entities_by_type(EntityType.ORGANIZATION)
        
        for person in persons:
            for org in organizations:
                if person.source_dataset == dataset_id and org.source_dataset == dataset_id:
                    # Check if they appear together
                    if self._check_cooccurrence(person, org):
                        rel = self._create_relationship(
                            person, org,
                            RelationshipType.BELONGS_TO,
                            0.6,
                            {'type': 'semantic'}
                        )
                        relationships.append(rel)
        
        return relationships
    
    def _check_cooccurrence(self, entity1: Entity, entity2: Entity) -> bool:
        """Check if two entities co-occur."""
        # Simplified check - in reality would check dataset rows
        return entity1.source_dataset == entity2.source_dataset
    
    def _create_relationship(self, source: Entity,
                          target: Entity,
                          rel_type: RelationshipType,
                          confidence: float,
                          evidence: Dict) -> Relationship:
        """Create relationship between entities."""
        rel_id = f"{rel_type.value}_{source.entity_id}_{target.entity_id}"
        
        if rel_id in self.relationships:
            existing = self.relationships[rel_id]
            existing.strength = min(existing.strength + 0.1, 1.0)
            return existing
        
        relationship = Relationship(
            relationship_id=rel_id,
            source_entity=source.entity_id,
            target_entity=target.entity_id,
            relationship_type=rel_type,
            strength=0.5,
            confidence=confidence,
            evidence=[evidence],
            properties={}
        )
        
        self.relationships[rel_id] = relationship
        
        # Add to graph
        self.relationship_graph.add_edge(
            source.entity_id, target.entity_id,
            relationship=rel_type.value,
            strength=confidence
        )
        
        return relationship
    
    def get_entity_neighbors(self, entity_id: str,
                            relationship_type: RelationshipType = None) -> List[str]:
        """Get neighboring entities."""
        if entity_id not in self.relationship_graph:
            return []
        
        neighbors = []
        for neighbor in self.relationship_graph.neighbors(entity_id):
            edge_data = self.relationship_graph.get_edge_data(entity_id, neighbor)
            if relationship_type is None or edge_data.get('relationship') == relationship_type.value:
                neighbors.append(neighbor)
        
        return neighbors
    
    def find_path(self, source_id: str, target_id: str) -> Optional[List[str]]:
        """Find path between two entities."""
        try:
            path = nx.shortest_path(self.relationship_graph, source_id, target_id)
            return path
        except nx.NetworkXNoPath:
            return None


class SemanticLayerBuilder:
    """Build semantic layers for business understanding."""
    
    def __init__(self):
        self.semantic_layers: Dict[str, SemanticLayer] = {}
        self.business_glossary: Dict[str, str] = {}
        self.metric_definitions: Dict[str, Dict] = {}
    
    def build_layer(self, df: pd.DataFrame,
                   layer_name: str,
                   domain: str) -> SemanticLayer:
        """Build semantic layer from data."""
        concepts = {}
        mappings = {}
        formulas = {}
        
        for col in df.columns:
            col_lower = col.lower()
            
            # Create business-friendly name
            business_name = self._create_business_name(col)
            mappings[col] = business_name
            
            # Define concept
            concepts[business_name] = {
                'technical_name': col,
                'description': self._generate_description(col, df[col]),
                'data_type': str(df[col].dtype),
                'domain': domain,
                'examples': df[col].dropna().head(3).tolist()
            }
            
            # Check if it's a calculated field
            if any(op in col_lower for op in ['total', 'sum', 'avg', 'rate', 'ratio']):
                formulas[business_name] = self._infer_formula(col, df)
        
        layer = SemanticLayer(
            layer_id=f"layer_{layer_name.lower().replace(' ', '_')}",
            name=layer_name,
            description=f"Semantic layer for {domain} domain",
            concepts=concepts,
            mappings=mappings,
            formulas=formulas
        )
        
        self.semantic_layers[layer.layer_id] = layer
        
        return layer
    
    def _create_business_name(self, technical_name: str) -> str:
        """Create business-friendly name."""
        # Replace underscores and camelCase
        name = re.sub(r'[_]', ' ', technical_name)
        name = re.sub(r'([a-z])([A-Z])', r'\1 \2', name)
        
        # Title case
        return name.title()
    
    def _generate_description(self, column: str,
                             series: pd.Series) -> str:
        """Generate description for column."""
        dtype = series.dtype
        
        if dtype in ['int64', 'float64']:
            return f"Numeric field representing {column.replace('_', ' ')} with values ranging from {series.min()} to {series.max()}"
        elif dtype == 'datetime64[ns]':
            return f"Date/time field for {column.replace('_', ' ')}"
        else:
            unique_count = series.nunique()
            return f"Categorical field for {column.replace('_', ' ')} with {unique_count} unique values"
    
    def _infer_formula(self, column: str, df: pd.DataFrame) -> str:
        """Infer formula for calculated field."""
        col_lower = column.lower()
        
        if 'total' in col_lower or 'sum' in col_lower:
            # Find potential components
            components = [c for c in df.columns if c != column and 
                         any(kw in c.lower() for kw in ['amount', 'price', 'cost', 'quantity'])]
            if components:
                return f"SUM({', '.join(components[:2])})"
        
        if 'avg' in col_lower or 'average' in col_lower:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                return f"AVG({numeric_cols[0]})"
        
        if 'rate' in col_lower or 'ratio' in col_lower:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) >= 2:
                return f"{numeric_cols[0]} / {numeric_cols[1]}"
        
        return f"CUSTOM_CALCULATION({column})"
    
    def translate_query(self, business_query: str,
                       layer_id: str) -> Dict[str, Any]:
        """Translate business query to technical terms."""
        layer = self.semantic_layers.get(layer_id)
        if not layer:
            return {'error': 'Layer not found'}
        
        technical_query = business_query
        used_concepts = []
        
        # Replace business terms with technical names
        for business_term, technical_term in layer.mappings.items():
            if business_term.lower() in business_query.lower():
                technical_query = technical_query.replace(business_term, technical_term)
                used_concepts.append(business_term)
        
        return {
            'original_query': business_query,
            'technical_query': technical_query,
            'concepts_used': used_concepts,
            'available_metrics': list(layer.formulas.keys())
        }


class KnowledgeGraph:
    """Main knowledge graph interface."""
    
    def __init__(self):
        self.entity_extractor = EntityExtractor()
        self.relationship_mapper = RelationshipMapper(self.entity_extractor)
        self.semantic_builder = SemanticLayerBuilder()
        self.datasets_processed: Set[str] = set()
    
    def process_dataset(self, df: pd.DataFrame,
                       dataset_id: str,
                       build_semantic_layer: bool = True) -> Dict[str, Any]:
        """Process dataset and build knowledge graph."""
        results = {
            'entities': [],
            'relationships': [],
            'semantic_layer': None
        }
        
        # 1. Extract entities
        for col in df.columns:
            entities = self.entity_extractor.extract_from_column(df, col, dataset_id)
            results['entities'].extend(entities)
        
        # 2. Discover relationships
        relationships = self.relationship_mapper.discover_relationships(df, dataset_id)
        results['relationships'] = relationships
        
        # 3. Build semantic layer
        if build_semantic_layer:
            layer = self.semantic_builder.build_layer(
                df, f"Layer_{dataset_id}", "General"
            )
            results['semantic_layer'] = layer
        
        self.datasets_processed.add(dataset_id)
        
        return results
    
    def query_graph(self, query_type: str,
                   params: Dict) -> List[Any]:
        """Query knowledge graph."""
        if query_type == 'entities_by_type':
            entity_type = params.get('entity_type')
            return self.entity_extractor.get_entities_by_type(entity_type)
        
        elif query_type == 'entity_neighbors':
            entity_id = params.get('entity_id')
            return self.relationship_mapper.get_entity_neighbors(entity_id)
        
        elif query_type == 'find_path':
            source = params.get('source')
            target = params.get('target')
            return self.relationship_mapper.find_path(source, target)
        
        return []
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """Get knowledge graph statistics."""
        return {
            'total_entities': len(self.entity_extractor.extracted_entities),
            'total_relationships': len(self.relationship_mapper.relationships),
            'entity_types': {
                et.value: len(ids) 
                for et, ids in self.entity_extractor.entity_index.items()
            },
            'datasets_processed': len(self.datasets_processed),
            'semantic_layers': len(self.semantic_builder.semantic_layers)
        }


# Global instance
knowledge_graph = KnowledgeGraph()


# Convenience functions
def build_knowledge_graph(df: pd.DataFrame,
                           dataset_id: str) -> Dict:
    """Quick function to build knowledge graph."""
    return knowledge_graph.process_dataset(df, dataset_id)


def find_entity_relationships(entity_id: str) -> List[str]:
    """Quick function to find entity relationships."""
    return knowledge_graph.relationship_mapper.get_entity_neighbors(entity_id)


def translate_business_query(query: str,
                             layer_id: str) -> Dict:
    """Quick function to translate business query."""
    return knowledge_graph.semantic_builder.translate_query(query, layer_id)


def get_knowledge_stats() -> Dict:
    """Quick function to get knowledge graph stats."""
    return knowledge_graph.get_graph_stats()

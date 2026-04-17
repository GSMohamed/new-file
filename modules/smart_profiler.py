"""
Smart Data Profiler Module
Auto-schema learning, relationship detection, and semantic understanding
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import re


@dataclass
class SchemaProfile:
    """Learned schema profile."""
    column_name: str
    inferred_type: str
    semantic_type: Optional[str]  # 'email', 'phone', 'date', 'name', etc.
    confidence: float
    sample_values: List[Any]
    null_rate: float
    uniqueness_ratio: float
    patterns_detected: List[str]
    relationships: List[str]
    learned_at: datetime = field(default_factory=datetime.now)


@dataclass
class Relationship:
    """Detected relationship between columns."""
    relationship_id: str
    source_column: str
    target_column: str
    relationship_type: str  # 'correlation', 'foreign_key', 'hierarchical', 'temporal'
    strength: float
    confidence: float
    evidence: Dict[str, Any]
    detected_at: datetime = field(default_factory=datetime.now)


@dataclass
class SemanticConcept:
    """Semantic concept learned from data."""
    concept_name: str
    concept_type: str  # 'entity', 'metric', 'dimension', 'time'
    related_columns: List[str]
    description: str
    examples: List[str]
    confidence: float


class SemanticTypeDetector:
    """Detect semantic types in columns."""
    
    def __init__(self):
        self.patterns = {
            'email': {
                'regex': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                'keywords': ['email', 'e-mail', 'mail'],
                'sample_check': 0.8
            },
            'phone': {
                'regex': r'^[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}$',
                'keywords': ['phone', 'mobile', 'tel', 'cell'],
                'sample_check': 0.8
            },
            'date': {
                'keywords': ['date', 'day', 'time', 'timestamp', 'created', 'updated'],
                'type_check': ['datetime64'],
                'sample_check': 0.9
            },
            'name': {
                'keywords': ['name', 'first_name', 'last_name', 'full_name', 'customer', 'user'],
                'pattern': 'text',
                'sample_check': 0.7
            },
            'address': {
                'keywords': ['address', 'street', 'city', 'country', 'location', 'zip'],
                'pattern': 'text',
                'sample_check': 0.6
            },
            'amount': {
                'keywords': ['amount', 'price', 'cost', 'revenue', 'salary', 'total', 'sum'],
                'type_check': ['int64', 'float64'],
                'sample_check': 0.8
            },
            'quantity': {
                'keywords': ['quantity', 'count', 'number', 'qty', 'volume', 'units'],
                'type_check': ['int64'],
                'sample_check': 0.8
            },
            'id': {
                'keywords': ['id', 'key', 'code', 'identifier', 'uuid'],
                'pattern': 'unique',
                'sample_check': 0.95
            },
            'percentage': {
                'keywords': ['rate', 'ratio', 'percentage', 'pct', 'share'],
                'range_check': (0, 100),
                'sample_check': 0.8
            },
            'category': {
                'keywords': ['type', 'category', 'status', 'group', 'class', 'segment'],
                'cardinality_check': (2, 50),
                'sample_check': 0.7
            }
        }
    
    def detect_semantic_type(self, df: pd.DataFrame,
                          column: str) -> Tuple[Optional[str], float]:
        """Detect semantic type of column."""
        col_data = df[column]
        col_name_lower = column.lower()
        
        best_match = None
        best_score = 0
        
        for sem_type, config in self.patterns.items():
            score = 0
            
            # Check column name keywords
            if any(kw in col_name_lower for kw in config.get('keywords', [])):
                score += 0.4
            
            # Check data type
            if 'type_check' in config:
                if str(col_data.dtype) in config['type_check']:
                    score += 0.3
            
            # Check regex pattern
            if 'regex' in config:
                sample = col_data.dropna().astype(str).head(100)
                matches = sample.str.match(config['regex']).sum()
                match_rate = matches / len(sample) if len(sample) > 0 else 0
                
                if match_rate >= config.get('sample_check', 0.8):
                    score += 0.3 * match_rate
            
            # Check value range
            if 'range_check' in config and col_data.dtype in ['int64', 'float64']:
                min_val, max_val = config['range_check']
                within_range = ((col_data >= min_val) & (col_data <= max_val)).mean()
                if within_range >= config.get('sample_check', 0.8):
                    score += 0.3 * within_range
            
            # Check cardinality
            if 'cardinality_check' in config:
                unique_count = col_data.nunique()
                min_card, max_card = config['cardinality_check']
                if min_card <= unique_count <= max_card:
                    score += 0.3
            
            # Check uniqueness for ID patterns
            if 'pattern' in config and config['pattern'] == 'unique':
                uniqueness = col_data.nunique() / len(col_data) if len(col_data) > 0 else 0
                if uniqueness >= config.get('sample_check', 0.95):
                    score += 0.3 * uniqueness
            
            if score > best_score and score > 0.5:  # Minimum threshold
                best_score = score
                best_match = sem_type
        
        return best_match, best_score


class RelationshipDetector:
    """Detect relationships between columns."""
    
    def __init__(self):
        self.detected_relationships: List[Relationship] = []
        self.correlation_threshold = 0.7
    
    def detect_relationships(self, df: pd.DataFrame,
                            dataset_id: str) -> List[Relationship]:
        """Detect all relationships in dataset."""
        relationships = []
        
        # 1. Correlation relationships
        relationships.extend(self._detect_correlations(df, dataset_id))
        
        # 2. Temporal relationships
        relationships.extend(self._detect_temporal_relationships(df, dataset_id))
        
        # 3. Hierarchical relationships
        relationships.extend(self._detect_hierarchical_relationships(df, dataset_id))
        
        # 4. Key relationships
        relationships.extend(self._detect_key_relationships(df, dataset_id))
        
        self.detected_relationships.extend(relationships)
        
        return relationships
    
    def _detect_correlations(self, df: pd.DataFrame,
                           dataset_id: str) -> List[Relationship]:
        """Detect correlation-based relationships."""
        relationships = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) < 2:
            return relationships
        
        corr_matrix = df[numeric_cols].corr()
        
        for i in range(len(numeric_cols)):
            for j in range(i+1, len(numeric_cols)):
                corr_val = corr_matrix.iloc[i, j]
                
                if abs(corr_val) > self.correlation_threshold:
                    rel = Relationship(
                        relationship_id=f"corr_{numeric_cols[i]}_{numeric_cols[j]}_{dataset_id}",
                        source_column=numeric_cols[i],
                        target_column=numeric_cols[j],
                        relationship_type='correlation',
                        strength=abs(corr_val),
                        confidence=abs(corr_val),
                        evidence={'correlation': corr_val}
                    )
                    relationships.append(rel)
        
        return relationships
    
    def _detect_temporal_relationships(self, df: pd.DataFrame,
                                     dataset_id: str) -> List[Relationship]:
        """Detect temporal relationships."""
        relationships = []
        
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        
        for date_col in datetime_cols:
            for other_col in df.columns:
                if other_col == date_col:
                    continue
                
                # Check if other column might be derived from date
                col_lower = other_col.lower()
                if any(term in col_lower for term in ['year', 'month', 'day', 'quarter']):
                    rel = Relationship(
                        relationship_id=f"temp_{date_col}_{other_col}_{dataset_id}",
                        source_column=date_col,
                        target_column=other_col,
                        relationship_type='temporal',
                        strength=0.9,
                        confidence=0.85,
                        evidence={'derived_from': date_col}
                    )
                    relationships.append(rel)
        
        return relationships
    
    def _detect_hierarchical_relationships(self, df: pd.DataFrame,
                                         dataset_id: str) -> List[Relationship]:
        """Detect hierarchical relationships (e.g., city -> country)."""
        relationships = []
        
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        for i, col1 in enumerate(categorical_cols):
            for col2 in categorical_cols[i+1:]:
                # Check if one column is more granular than other
                unique1 = df[col1].nunique()
                unique2 = df[col2].nunique()
                
                if unique1 > unique2 and unique2 > 1:
                    # Check if col2 values map consistently to col1
                    consistency = df.groupby(col2)[col1].nunique()
                    if consistency.mean() < 2:  # Mostly 1-to-many
                        rel = Relationship(
                            relationship_id=f"hier_{col2}_{col1}_{dataset_id}",
                            source_column=col2,
                            target_column=col1,
                            relationship_type='hierarchical',
                            strength=0.8,
                            confidence=0.75,
                            evidence={
                                'parent_cardinality': unique2,
                                'child_cardinality': unique1,
                                'consistency': consistency.mean()
                            }
                        )
                        relationships.append(rel)
        
        return relationships
    
    def _detect_key_relationships(self, df: pd.DataFrame,
                                dataset_id: str) -> List[Relationship]:
        """Detect potential foreign key relationships."""
        relationships = []
        
        # Find columns that might be keys
        potential_keys = []
        for col in df.columns:
            uniqueness = df[col].nunique() / len(df) if len(df) > 0 else 0
            if uniqueness == 1.0 and df[col].notna().all():
                potential_keys.append(col)
        
        for key_col in potential_keys:
            # This column is likely a primary key
            rel = Relationship(
                relationship_id=f"pk_{key_col}_{dataset_id}",
                source_column=key_col,
                target_column='',
                relationship_type='primary_key',
                strength=1.0,
                confidence=0.9,
                evidence={'uniqueness': 1.0}
            )
            relationships.append(rel)
        
        return relationships
    
    def get_related_columns(self, column: str,
                           relationship_type: str = None) -> List[str]:
        """Get columns related to given column."""
        related = []
        
        for rel in self.detected_relationships:
            if rel.source_column == column:
                if relationship_type is None or rel.relationship_type == relationship_type:
                    related.append(rel.target_column)
            elif rel.target_column == column:
                if relationship_type is None or rel.relationship_type == relationship_type:
                    related.append(rel.source_column)
        
        return list(set(related))


class SchemaLearner:
    """Learn and remember schema patterns across datasets."""
    
    def __init__(self):
        self.semantic_detector = SemanticTypeDetector()
        self.relationship_detector = RelationshipDetector()
        
        self.schema_memory: Dict[str, List[SchemaProfile]] = {}
        self.semantic_concepts: Dict[str, SemanticConcept] = {}
        self.column_patterns: Dict[str, List[Dict]] = defaultdict(list)
    
    def profile_dataset(self, df: pd.DataFrame,
                       dataset_id: str) -> Dict[str, Any]:
        """
        Profile dataset and learn schema.
        
        Returns:
            Complete profile with schema and relationships
        """
        profiles = []
        
        for col in df.columns:
            # Detect semantic type
            sem_type, confidence = self.semantic_detector.detect_semantic_type(df, col)
            
            # Analyze column
            col_data = df[col]
            
            profile = SchemaProfile(
                column_name=col,
                inferred_type=str(col_data.dtype),
                semantic_type=sem_type,
                confidence=confidence,
                sample_values=col_data.dropna().head(5).tolist(),
                null_rate=col_data.isnull().mean(),
                uniqueness_ratio=col_data.nunique() / len(col_data) if len(col_data) > 0 else 0,
                patterns_detected=self._detect_column_patterns(col_data),
                relationships=[]
            )
            
            profiles.append(profile)
            
            # Store in memory
            self.column_patterns[col].append({
                'dataset_id': dataset_id,
                'semantic_type': sem_type,
                'confidence': confidence,
                'learned_at': datetime.now()
            })
        
        # Detect relationships
        relationships = self.relationship_detector.detect_relationships(df, dataset_id)
        
        # Update profiles with relationships
        for profile in profiles:
            related = self.relationship_detector.get_related_columns(profile.column_name)
            profile.relationships = related
        
        # Extract semantic concepts
        concepts = self._extract_semantic_concepts(profiles, dataset_id)
        
        # Store schema
        self.schema_memory[dataset_id] = profiles
        
        return {
            'dataset_id': dataset_id,
            'profiles': profiles,
            'relationships': relationships,
            'concepts': concepts,
            'summary': self._generate_summary(profiles)
        }
    
    def _detect_column_patterns(self, series: pd.Series) -> List[str]:
        """Detect patterns in column values."""
        patterns = []
        
        # Check for sequential patterns
        if series.dtype in ['int64', 'float64']:
            diffs = series.diff().dropna()
            if len(diffs) > 1 and diffs.std() < 0.01:
                patterns.append('sequential')
        
        # Check for uniform distribution
        if series.dtype in ['int64', 'float64']:
            from scipy import stats
            try:
                _, p_value = stats.kstest(series.dropna(), 'uniform')
                if p_value > 0.05:
                    patterns.append('uniform_distribution')
            except:
                pass
        
        # Check for common prefixes
        if series.dtype == 'object':
            str_vals = series.dropna().astype(str)
            if len(str_vals) > 0:
                prefixes = [v[:3] for v in str_vals.head(100)]
                from collections import Counter
                most_common = Counter(prefixes).most_common(1)
                if most_common and most_common[0][1] / len(prefixes) > 0.3:
                    patterns.append(f'common_prefix:{most_common[0][0]}')
        
        return patterns
    
    def _extract_semantic_concepts(self, profiles: List[SchemaProfile],
                                  dataset_id: str) -> List[SemanticConcept]:
        """Extract semantic concepts from profiles."""
        concepts = []
        
        # Group by semantic type
        by_type = defaultdict(list)
        for profile in profiles:
            if profile.semantic_type:
                by_type[profile.semantic_type].append(profile)
        
        for sem_type, type_profiles in by_type.items():
            concept = SemanticConcept(
                concept_name=f"{sem_type}_concept",
                concept_type='entity' if sem_type in ['email', 'phone', 'name', 'id'] else 'metric',
                related_columns=[p.column_name for p in type_profiles],
                description=f"Detected {sem_type} information",
                examples=[p.sample_values[0] for p in type_profiles if p.sample_values][:3],
                confidence=np.mean([p.confidence for p in type_profiles])
            )
            concepts.append(concept)
            self.semantic_concepts[concept.concept_name] = concept
        
        return concepts
    
    def _generate_summary(self, profiles: List[SchemaProfile]) -> Dict:
        """Generate profile summary."""
        return {
            'total_columns': len(profiles),
            'semantic_types_detected': len([p for p in profiles if p.semantic_type]),
            'high_confidence_detections': len([p for p in profiles if p.confidence > 0.8]),
            'avg_null_rate': np.mean([p.null_rate for p in profiles]),
            'key_columns': [p.column_name for p in profiles if p.uniqueness_ratio == 1.0]
        }
    
    def suggest_schema_for_new_data(self, columns: List[str]) -> Dict[str, str]:
        """Suggest schema for new data based on learned patterns."""
        suggestions = {}
        
        for col in columns:
            col_lower = col.lower()
            
            # Check learned patterns
            if col in self.column_patterns:
                patterns = self.column_patterns[col]
                if patterns:
                    # Get most common semantic type
                    from collections import Counter
                    types = [p['semantic_type'] for p in patterns if p['semantic_type']]
                    if types:
                        most_common = Counter(types).most_common(1)[0][0]
                        suggestions[col] = most_common
                        continue
            
            # Check known patterns
            for sem_type, config in self.semantic_detector.patterns.items():
                if any(kw in col_lower for kw in config.get('keywords', [])):
                    suggestions[col] = sem_type
                    break
        
        return suggestions
    
    def find_similar_schemas(self, dataset_id: str,
                            min_similarity: float = 0.6) -> List[Tuple[str, float]]:
        """Find datasets with similar schemas."""
        target_profiles = self.schema_memory.get(dataset_id, [])
        if not target_profiles:
            return []
        
        similarities = []
        
        for other_id, other_profiles in self.schema_memory.items():
            if other_id == dataset_id:
                continue
            
            # Compare semantic types
            target_types = {p.column_name: p.semantic_type for p in target_profiles}
            other_types = {p.column_name: p.semantic_type for p in other_profiles}
            
            # Calculate overlap
            common_semantic_types = set(target_types.values()) & set(other_types.values())
            all_types = set(target_types.values()) | set(other_types.values())
            
            if all_types:
                similarity = len(common_semantic_types) / len(all_types)
                if similarity >= min_similarity:
                    similarities.append((other_id, similarity))
        
        return sorted(similarities, key=lambda x: x[1], reverse=True)
    
    def get_learned_knowledge(self) -> Dict[str, Any]:
        """Get all learned knowledge."""
        return {
            'datasets_profiled': len(self.schema_memory),
            'semantic_concepts': len(self.semantic_concepts),
            'relationships_detected': len(self.relationship_detector.detected_relationships),
            'column_patterns_learned': sum(len(v) for v in self.column_patterns.values()),
            'common_semantic_types': self._get_common_semantic_types()
        }
    
    def _get_common_semantic_types(self) -> Dict[str, int]:
        """Get frequency of semantic types."""
        from collections import Counter
        
        all_types = []
        for patterns in self.column_patterns.values():
            for p in patterns:
                if p['semantic_type']:
                    all_types.append(p['semantic_type'])
        
        return dict(Counter(all_types).most_common())


# Global instance
schema_learner = SchemaLearner()


# Convenience functions
def profile_dataset(df: pd.DataFrame, dataset_id: str) -> Dict:
    """Quick function to profile dataset."""
    return schema_learner.profile_dataset(df, dataset_id)


def detect_column_semantic_type(df: pd.DataFrame, column: str) -> Tuple[Optional[str], float]:
    """Quick function to detect semantic type."""
    return schema_learner.semantic_detector.detect_semantic_type(df, column)


def suggest_schema(columns: List[str]) -> Dict[str, str]:
    """Quick function to suggest schema."""
    return schema_learner.suggest_schema_for_new_data(columns)


def find_related_columns(column: str) -> List[str]:
    """Quick function to find related columns."""
    return schema_learner.relationship_detector.get_related_columns(column)

"""
Data Similarity & Clustering Module
Dataset similarity detection, pattern matching, and automatic clustering
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import DBSCAN, KMeans
import hashlib


@dataclass
class DatasetFingerprint:
    """Fingerprint of dataset characteristics."""
    fingerprint_id: str
    dataset_id: str
    column_signatures: Dict[str, str]
    type_distribution: Dict[str, int]
    statistical_signature: Dict[str, float]
    semantic_signature: List[str]
    size_signature: Tuple[int, int]
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class SimilarityMatch:
    """Dataset similarity match result."""
    dataset_a: str
    dataset_b: str
    similarity_score: float
    matching_columns: List[Tuple[str, str, float]]  # (col_a, col_b, score)
    matching_patterns: List[str]
    match_type: str  # 'schema', 'content', 'semantic', 'hybrid'
    confidence: float


@dataclass
class DataCluster:
    """Cluster of similar datasets."""
    cluster_id: str
    cluster_name: str
    datasets: List[str]
    common_characteristics: Dict[str, Any]
    centroid_fingerprint: Optional[DatasetFingerprint]
    created_at: datetime = field(default_factory=datetime.now)


class DatasetFingerprinter:
    """Generate fingerprints for datasets."""
    
    def __init__(self):
        self.fingerprints: Dict[str, DatasetFingerprint] = {}
        self.semantic_types = ['numeric', 'categorical', 'datetime', 'text', 'id']
    
    def generate_fingerprint(self, df: pd.DataFrame,
                            dataset_id: str) -> DatasetFingerprint:
        """Generate fingerprint for dataset."""
        # Column signatures
        column_signatures = {}
        for col in df.columns:
            sig = self._generate_column_signature(df[col])
            column_signatures[col] = sig
        
        # Type distribution
        type_distribution = self._get_type_distribution(df)
        
        # Statistical signature
        statistical_signature = self._get_statistical_signature(df)
        
        # Semantic signature
        semantic_signature = self._get_semantic_signature(df)
        
        fingerprint = DatasetFingerprint(
            fingerprint_id=f"fp_{dataset_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            dataset_id=dataset_id,
            column_signatures=column_signatures,
            type_distribution=type_distribution,
            statistical_signature=statistical_signature,
            semantic_signature=semantic_signature,
            size_signature=(len(df), len(df.columns))
        )
        
        self.fingerprints[dataset_id] = fingerprint
        
        return fingerprint
    
    def _generate_column_signature(self, series: pd.Series) -> str:
        """Generate signature for a column."""
        # Type
        dtype = str(series.dtype)
        
        # Null rate (binned)
        null_rate = series.isnull().mean()
        null_bin = 'low' if null_rate < 0.01 else 'medium' if null_rate < 0.2 else 'high'
        
        # Cardinality (for categoricals)
        if series.dtype == 'object':
            unique_ratio = series.nunique() / len(series) if len(series) > 0 else 0
            card_bin = 'low' if unique_ratio < 0.1 else 'medium' if unique_ratio < 0.5 else 'high'
        else:
            card_bin = 'na'
        
        # Value range (for numeric)
        if series.dtype in ['int64', 'float64']:
            data = series.dropna()
            if len(data) > 0:
                mean = data.mean()
                std = data.std()
                range_sig = f"mean:{mean:.1f},std:{std:.1f}"
            else:
                range_sig = "empty"
        else:
            range_sig = "na"
        
        return f"{dtype}|{null_bin}|{card_bin}|{hashlib.md5(range_sig.encode()).hexdigest()[:8]}"
    
    def _get_type_distribution(self, df: pd.DataFrame) -> Dict[str, int]:
        """Get distribution of data types."""
        distribution = defaultdict(int)
        
        for col in df.columns:
            dtype = str(df[col].dtype)
            if 'int' in dtype or 'float' in dtype:
                distribution['numeric'] += 1
            elif 'datetime' in dtype:
                distribution['datetime'] += 1
            elif 'object' in dtype:
                if df[col].str.len().mean() > 50:
                    distribution['text'] += 1
                else:
                    distribution['categorical'] += 1
            else:
                distribution['other'] += 1
        
        return dict(distribution)
    
    def _get_statistical_signature(self, df: pd.DataFrame) -> Dict[str, float]:
        """Get statistical signature."""
        numeric_cols = df.select_dtypes(include=[np.number])
        
        if numeric_cols.empty:
            return {}
        
        stats = {}
        for col in numeric_cols.columns:
            data = numeric_cols[col].dropna()
            if len(data) > 0:
                # Normalize to 0-1 range for comparison
                min_val, max_val = data.min(), data.max()
                if max_val > min_val:
                    normalized_mean = (data.mean() - min_val) / (max_val - min_val)
                    normalized_std = data.std() / (max_val - min_val)
                    stats[f"{col}_mean"] = normalized_mean
                    stats[f"{col}_std"] = normalized_std
        
        return stats
    
    def _get_semantic_signature(self, df: pd.DataFrame) -> List[str]:
        """Get semantic signature based on column names."""
        semantic_keywords = {
            'id': ['id', 'key', 'code', 'identifier'],
            'name': ['name', 'title', 'label', 'description'],
            'date': ['date', 'time', 'timestamp', 'created', 'updated'],
            'amount': ['amount', 'price', 'cost', 'revenue', 'salary', 'total'],
            'quantity': ['quantity', 'count', 'number', 'qty', 'volume'],
            'location': ['city', 'country', 'address', 'location', 'region'],
            'person': ['user', 'customer', 'employee', 'client', 'person'],
            'status': ['status', 'state', 'type', 'category', 'group']
        }
        
        signature = []
        for col in df.columns:
            col_lower = col.lower()
            for sem_type, keywords in semantic_keywords.items():
                if any(kw in col_lower for kw in keywords):
                    signature.append(sem_type)
                    break
        
        return signature
    
    def get_fingerprint(self, dataset_id: str) -> Optional[DatasetFingerprint]:
        """Get fingerprint for dataset."""
        return self.fingerprints.get(dataset_id)


class SimilarityMatcher:
    """Match and compare dataset similarity."""
    
    def __init__(self, fingerprinter: DatasetFingerprinter):
        self.fingerprinter = fingerprinter
        self.similarity_cache: Dict[str, SimilarityMatch] = {}
    
    def calculate_similarity(self, dataset_a: str,
                           dataset_b: str) -> SimilarityMatch:
        """Calculate similarity between two datasets."""
        fp_a = self.fingerprinter.get_fingerprint(dataset_a)
        fp_b = self.fingerprinter.get_fingerprint(dataset_b)
        
        if not fp_a or not fp_b:
            return None
        
        # Calculate different similarity dimensions
        schema_sim = self._schema_similarity(fp_a, fp_b)
        content_sim = self._content_similarity(fp_a, fp_b)
        semantic_sim = self._semantic_similarity(fp_a, fp_b)
        
        # Weighted combination
        overall_sim = 0.4 * schema_sim + 0.3 * content_sim + 0.3 * semantic_sim
        
        # Find matching columns
        matching_cols = self._find_matching_columns(fp_a, fp_b)
        
        # Identify matching patterns
        matching_patterns = self._identify_matching_patterns(fp_a, fp_b)
        
        # Determine match type
        if schema_sim > 0.8:
            match_type = 'schema'
        elif semantic_sim > 0.7:
            match_type = 'semantic'
        elif content_sim > 0.6:
            match_type = 'content'
        else:
            match_type = 'hybrid'
        
        match = SimilarityMatch(
            dataset_a=dataset_a,
            dataset_b=dataset_b,
            similarity_score=overall_sim,
            matching_columns=matching_cols,
            matching_patterns=matching_patterns,
            match_type=match_type,
            confidence=min(overall_sim * 1.2, 1.0)
        )
        
        # Cache result
        cache_key = f"{dataset_a}_{dataset_b}"
        self.similarity_cache[cache_key] = match
        
        return match
    
    def _schema_similarity(self, fp_a: DatasetFingerprint,
                          fp_b: DatasetFingerprint) -> float:
        """Calculate schema-based similarity."""
        # Compare type distributions
        types_a = set(fp_a.type_distribution.keys())
        types_b = set(fp_b.type_distribution.keys())
        
        type_overlap = len(types_a & types_b) / max(len(types_a | types_b), 1)
        
        # Compare column signatures
        sigs_a = set(fp_a.column_signatures.values())
        sigs_b = set(fp_b.column_signatures.values())
        
        sig_overlap = len(sigs_a & sigs_b) / max(len(sigs_a | sigs_b), 1)
        
        # Size similarity
        size_sim = 1 - abs(fp_a.size_signature[1] - fp_b.size_signature[1]) / max(fp_a.size_signature[1], fp_b.size_signature[1], 1)
        
        return (type_overlap + sig_overlap + size_sim) / 3
    
    def _content_similarity(self, fp_a: DatasetFingerprint,
                         fp_b: DatasetFingerprint) -> float:
        """Calculate content-based similarity."""
        # Compare statistical signatures
        stats_a = fp_a.statistical_signature
        stats_b = fp_b.statistical_signature
        
        if not stats_a or not stats_b:
            return 0.5
        
        # Find common keys
        common_keys = set(stats_a.keys()) & set(stats_b.keys())
        
        if not common_keys:
            return 0.3
        
        # Calculate similarity for common statistics
        diffs = []
        for key in common_keys:
            diff = abs(stats_a[key] - stats_b[key])
            diffs.append(1 - min(diff, 1.0))  # Convert to similarity
        
        return np.mean(diffs) if diffs else 0.0
    
    def _semantic_similarity(self, fp_a: DatasetFingerprint,
                          fp_b: DatasetFingerprint) -> float:
        """Calculate semantic similarity."""
        sem_a = set(fp_a.semantic_signature)
        sem_b = set(fp_b.semantic_signature)
        
        if not sem_a or not sem_b:
            return 0.0
        
        # Jaccard similarity
        intersection = len(sem_a & sem_b)
        union = len(sem_a | sem_b)
        
        return intersection / union if union > 0 else 0.0
    
    def _find_matching_columns(self, fp_a: DatasetFingerprint,
                             fp_b: DatasetFingerprint) -> List[Tuple[str, str, float]]:
        """Find matching columns between datasets."""
        matches = []
        
        for col_a, sig_a in fp_a.column_signatures.items():
            for col_b, sig_b in fp_b.column_signatures.items():
                if sig_a == sig_b:
                    matches.append((col_a, col_b, 1.0))
                else:
                    # Check partial match
                    parts_a = sig_a.split('|')
                    parts_b = sig_b.split('|')
                    matches_count = sum(1 for a, b in zip(parts_a, parts_b) if a == b)
                    if matches_count >= 2:
                        score = matches_count / len(parts_a)
                        matches.append((col_a, col_b, score))
        
        # Sort by score and return top matches
        matches.sort(key=lambda x: x[2], reverse=True)
        return matches[:10]
    
    def _identify_matching_patterns(self, fp_a: DatasetFingerprint,
                                  fp_b: DatasetFingerprint) -> List[str]:
        """Identify matching patterns."""
        patterns = []
        
        # Check for similar size
        if abs(fp_a.size_signature[0] - fp_b.size_signature[0]) < 100:
            patterns.append('similar_row_count')
        
        # Check for similar column count
        if fp_a.size_signature[1] == fp_b.size_signature[1]:
            patterns.append('same_column_count')
        
        # Check for same semantic types
        common_semantic = set(fp_a.semantic_signature) & set(fp_b.semantic_signature)
        if common_semantic:
            patterns.append(f"shared_semantic_types:{','.join(common_semantic)}")
        
        return patterns
    
    def find_similar_datasets(self, dataset_id: str,
                             min_similarity: float = 0.6,
                             max_results: int = 5) -> List[SimilarityMatch]:
        """Find datasets similar to given dataset."""
        matches = []
        
        for other_id in self.fingerprinter.fingerprints.keys():
            if other_id == dataset_id:
                continue
            
            match = self.calculate_similarity(dataset_id, other_id)
            
            if match and match.similarity_score >= min_similarity:
                matches.append(match)
        
        # Sort by similarity
        matches.sort(key=lambda x: x.similarity_score, reverse=True)
        
        return matches[:max_results]
    
    def find_duplicates(self, threshold: float = 0.95) -> List[Tuple[str, str]]:
        """Find potential duplicate datasets."""
        duplicates = []
        
        datasets = list(self.fingerprinter.fingerprints.keys())
        
        for i, ds_a in enumerate(datasets):
            for ds_b in datasets[i+1:]:
                match = self.calculate_similarity(ds_a, ds_b)
                
                if match and match.similarity_score >= threshold:
                    duplicates.append((ds_a, ds_b))
        
        return duplicates


class DatasetClusterer:
    """Cluster datasets based on similarity."""
    
    def __init__(self, fingerprinter: DatasetFingerprinter):
        self.fingerprinter = fingerprinter
        self.clusters: Dict[str, DataCluster] = {}
        self.dataset_to_cluster: Dict[str, str] = {}
    
    def cluster_datasets(self, dataset_ids: List[str],
                        n_clusters: Optional[int] = None) -> List[DataCluster]:
        """Cluster datasets using similarity."""
        if len(dataset_ids) < 2:
            return []
        
        # Get fingerprints
        fingerprints = []
        valid_ids = []
        
        for ds_id in dataset_ids:
            fp = self.fingerprinter.get_fingerprint(ds_id)
            if fp:
                fingerprints.append(fp)
                valid_ids.append(ds_id)
        
        if len(fingerprints) < 2:
            return []
        
        # Create feature vectors
        feature_vectors = self._create_feature_vectors(fingerprints)
        
        # Determine number of clusters
        if n_clusters is None:
            n_clusters = min(int(np.sqrt(len(fingerprints))), 5)
        
        # Cluster
        if len(feature_vectors) >= n_clusters:
            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            labels = kmeans.fit_predict(feature_vectors)
        else:
            labels = list(range(len(feature_vectors)))
        
        # Create clusters
        clusters = []
        for cluster_idx in range(max(labels) + 1):
            cluster_datasets = [
                valid_ids[i] for i, label in enumerate(labels) 
                if label == cluster_idx
            ]
            
            if cluster_datasets:
                # Calculate common characteristics
                common_chars = self._find_common_characteristics(
                    [self.fingerprinter.get_fingerprint(ds) for ds in cluster_datasets]
                )
                
                cluster = DataCluster(
                    cluster_id=f"cluster_{cluster_idx}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    cluster_name=self._generate_cluster_name(common_chars),
                    datasets=cluster_datasets,
                    common_characteristics=common_chars,
                    centroid_fingerprint=None  # Could calculate centroid
                )
                
                clusters.append(cluster)
                
                # Update mappings
                self.clusters[cluster.cluster_id] = cluster
                for ds in cluster_datasets:
                    self.dataset_to_cluster[ds] = cluster.cluster_id
        
        return clusters
    
    def _create_feature_vectors(self, fingerprints: List[DatasetFingerprint]) -> np.ndarray:
        """Create feature vectors from fingerprints."""
        vectors = []
        
        for fp in fingerprints:
            # Type distribution features
            type_feats = [
                fp.type_distribution.get('numeric', 0),
                fp.type_distribution.get('categorical', 0),
                fp.type_distribution.get('datetime', 0),
                fp.type_distribution.get('text', 0)
            ]
            
            # Size features (normalized)
            size_feats = [
                fp.size_signature[0] / 10000,  # Rows
                fp.size_signature[1] / 50       # Columns
            ]
            
            # Semantic features
            semantic_feats = [
                1 if 'id' in fp.semantic_signature else 0,
                1 if 'date' in fp.semantic_signature else 0,
                1 if 'amount' in fp.semantic_signature else 0,
                1 if 'name' in fp.semantic_signature else 0
            ]
            
            vector = type_feats + size_feats + semantic_feats
            vectors.append(vector)
        
        return np.array(vectors)
    
    def _find_common_characteristics(self,
                                    fingerprints: List[DatasetFingerprint]) -> Dict[str, Any]:
        """Find common characteristics among clustered datasets."""
        if not fingerprints:
            return {}
        
        # Common semantic types
        all_semantic = [set(fp.semantic_signature) for fp in fingerprints]
        common_semantic = set.intersection(*all_semantic) if all_semantic else set()
        
        # Average size
        avg_rows = np.mean([fp.size_signature[0] for fp in fingerprints])
        avg_cols = np.mean([fp.size_signature[1] for fp in fingerprints])
        
        # Common type distribution pattern
        type_patterns = [fp.type_distribution for fp in fingerprints]
        
        return {
            'common_semantic_types': list(common_semantic),
            'average_rows': int(avg_rows),
            'average_columns': int(avg_cols),
            'dataset_count': len(fingerprints),
            'type_pattern': type_patterns[0] if type_patterns else {}
        }
    
    def _generate_cluster_name(self, common_chars: Dict) -> str:
        """Generate name for cluster."""
        if common_chars.get('common_semantic_types'):
            types = common_chars['common_semantic_types'][:2]
            return f"Cluster: {', '.join(types).title()} Datasets"
        
        return f"Dataset Cluster ({common_chars.get('dataset_count', 0)} items)"
    
    def get_cluster_for_dataset(self, dataset_id: str) -> Optional[DataCluster]:
        """Get cluster for a dataset."""
        cluster_id = self.dataset_to_cluster.get(dataset_id)
        if cluster_id:
            return self.clusters.get(cluster_id)
        return None
    
    def find_outliers(self, dataset_ids: List[str]) -> List[str]:
        """Find outlier datasets that don't fit well in clusters."""
        if len(dataset_ids) < 3:
            return []
        
        # Cluster with DBSCAN to find outliers
        fingerprints = []
        valid_ids = []
        
        for ds_id in dataset_ids:
            fp = self.fingerprinter.get_fingerprint(ds_id)
            if fp:
                fingerprints.append(fp)
                valid_ids.append(ds_id)
        
        if len(fingerprints) < 3:
            return []
        
        feature_vectors = self._create_feature_vectors(fingerprints)
        
        # Use DBSCAN
        dbscan = DBSCAN(eps=0.5, min_samples=2)
        labels = dbscan.fit_predict(feature_vectors)
        
        # Find outliers (label == -1)
        outliers = [valid_ids[i] for i, label in enumerate(labels) if label == -1]
        
        return outliers


class PatternMatcher:
    """Match patterns across datasets."""
    
    def __init__(self):
        self.pattern_library: Dict[str, Dict] = {}
        self.matched_patterns: List[Dict] = []
    
    def extract_patterns(self, df: pd.DataFrame,
                        dataset_id: str) -> List[Dict]:
        """Extract patterns from dataset."""
        patterns = []
        
        # Column naming patterns
        naming_pattern = self._detect_naming_pattern(df.columns)
        if naming_pattern:
            patterns.append({
                'type': 'naming',
                'pattern': naming_pattern,
                'dataset': dataset_id
            })
        
        # Value patterns
        for col in df.columns:
            if df[col].dtype == 'object':
                value_pattern = self._detect_value_pattern(df[col])
                if value_pattern:
                    patterns.append({
                        'type': 'value',
                        'column': col,
                        'pattern': value_pattern,
                        'dataset': dataset_id
                    })
        
        # Statistical patterns
        stat_pattern = self._detect_statistical_pattern(df)
        if stat_pattern:
            patterns.append({
                'type': 'statistical',
                'pattern': stat_pattern,
                'dataset': dataset_id
            })
        
        return patterns
    
    def _detect_naming_pattern(self, columns: List[str]) -> Optional[str]:
        """Detect column naming pattern."""
        # Check for prefixes/suffixes
        prefixes = defaultdict(int)
        suffixes = defaultdict(int)
        
        for col in columns:
            parts = col.split('_')
            if len(parts) > 1:
                prefixes[parts[0]] += 1
                suffixes[parts[-1]] += 1
        
        # Find common patterns
        common_prefix = max(prefixes.items(), key=lambda x: x[1]) if prefixes else (None, 0)
        common_suffix = max(suffixes.items(), key=lambda x: x[1]) if suffixes else (None, 0)
        
        if common_prefix[1] >= 3:
            return f"prefix:{common_prefix[0]}"
        
        if common_suffix[1] >= 3:
            return f"suffix:{common_suffix[0]}"
        
        return None
    
    def _detect_value_pattern(self, series: pd.Series) -> Optional[str]:
        """Detect value patterns."""
        sample = series.dropna().astype(str).head(100)
        
        if len(sample) == 0:
            return None
        
        # Check for ID patterns
        if sample.str.match(r'^[A-Z]{2,}\d+$').all():
            return 'code_pattern'
        
        # Check for email patterns
        if sample.str.contains('@').mean() > 0.5:
            return 'email_pattern'
        
        # Check for date patterns
        if sample.str.match(r'\d{4}-\d{2}-\d{2}').mean() > 0.5:
            return 'date_pattern'
        
        return None
    
    def _detect_statistical_pattern(self, df: pd.DataFrame) -> Optional[str]:
        """Detect statistical patterns."""
        numeric_cols = df.select_dtypes(include=[np.number])
        
        if numeric_cols.empty:
            return None
        
        # Check for normalized data (0-1 or 0-100)
        normalized_count = 0
        for col in numeric_cols.columns:
            min_val = numeric_cols[col].min()
            max_val = numeric_cols[col].max()
            if (min_val >= 0 and max_val <= 1) or (min_val >= 0 and max_val <= 100):
                normalized_count += 1
        
        if normalized_count >= len(numeric_cols.columns) * 0.5:
            return 'normalized_data'
        
        return None
    
    def find_matching_patterns(self, pattern_type: str,
                             pattern_value: str) -> List[str]:
        """Find datasets with matching patterns."""
        matching = []
        
        for pattern_id, pattern_info in self.pattern_library.items():
            if (pattern_info.get('type') == pattern_type and 
                pattern_info.get('pattern') == pattern_value):
                matching.append(pattern_info.get('dataset'))
        
        return matching


# Global instances
dataset_fingerprinter = DatasetFingerprinter()
similarity_matcher = SimilarityMatcher(dataset_fingerprinter)
dataset_clusterer = DatasetClusterer(dataset_fingerprinter)
pattern_matcher = PatternMatcher()


# Convenience functions
def generate_dataset_fingerprint(df: pd.DataFrame,
                                dataset_id: str) -> DatasetFingerprint:
    """Quick function to generate fingerprint."""
    return dataset_fingerprinter.generate_fingerprint(df, dataset_id)


def find_similar_datasets(dataset_id: str,
                         min_similarity: float = 0.6) -> List[SimilarityMatch]:
    """Quick function to find similar datasets."""
    return similarity_matcher.find_similar_datasets(dataset_id, min_similarity)


def cluster_datasets(dataset_ids: List[str],
                   n_clusters: Optional[int] = None) -> List[DataCluster]:
    """Quick function to cluster datasets."""
    return dataset_clusterer.cluster_datasets(dataset_ids, n_clusters)


def detect_dataset_duplicates(threshold: float = 0.95) -> List[Tuple[str, str]]:
    """Quick function to detect duplicates."""
    return similarity_matcher.find_duplicates(threshold)

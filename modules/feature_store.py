"""
Feature Store Module
Centralized ML features management, versioning, and serving
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import json


class FeatureType(Enum):
    """Types of features."""
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"
    TEXT = "text"
    BOOLEAN = "boolean"
    ARRAY = "array"
    EMBEDDING = "embedding"


class FeatureStoreType(Enum):
    """Feature store storage types."""
    OFFLINE = "offline"  # Batch features
    ONLINE = "online"      # Real-time features


@dataclass
class Feature:
    """Feature definition."""
    feature_id: str
    name: str
    description: str
    feature_type: FeatureType
    entity_type: str  # e.g., 'user', 'product', 'transaction'
    data_type: str
    transformation: Optional[str] = None
    default_value: Any = None
    tags: List[str] = field(default_factory=list)
    owner: str = "system"
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class FeatureValue:
    """Feature value for an entity."""
    feature_id: str
    entity_id: str
    value: Any
    timestamp: datetime
    event_timestamp: Optional[datetime] = None
    feature_store_type: FeatureStoreType = FeatureStoreType.OFFLINE


@dataclass
class FeatureSet:
    """Collection of features for ML."""
    feature_set_id: str
    name: str
    description: str
    features: List[str]  # feature_ids
    entity_type: str
    owner: str
    created_at: datetime
    version: str = "1.0.0"
    is_serving: bool = False


@dataclass
class FeatureStatistics:
    """Statistics for a feature."""
    feature_id: str
    entity_count: int
    null_count: int
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    top_values: Optional[Dict] = None
    computed_at: datetime = field(default_factory=datetime.now)


class FeatureRegistry:
    """Registry for feature definitions."""
    
    def __init__(self):
        self.features: Dict[str, Feature] = {}
        self.feature_sets: Dict[str, FeatureSet] = {}
        self.statistics: Dict[str, FeatureStatistics] = {}
    
    def register_feature(self, name: str, description: str,
                        feature_type: FeatureType,
                        entity_type: str,
                        data_type: str,
                        transformation: str = None,
                        default_value: Any = None,
                        tags: List[str] = None,
                        owner: str = "system") -> Feature:
        """Register a new feature."""
        feature_id = f"{entity_type}.{name}"
        
        feature = Feature(
            feature_id=feature_id,
            name=name,
            description=description,
            feature_type=feature_type,
            entity_type=entity_type,
            data_type=data_type,
            transformation=transformation,
            default_value=default_value,
            tags=tags or [],
            owner=owner
        )
        
        self.features[feature_id] = feature
        return feature
    
    def get_feature(self, feature_id: str) -> Optional[Feature]:
        """Get feature by ID."""
        return self.features.get(feature_id)
    
    def list_features(self, entity_type: str = None,
                     tags: List[str] = None) -> List[Feature]:
        """List features with optional filtering."""
        features = list(self.features.values())
        
        if entity_type:
            features = [f for f in features if f.entity_type == entity_type]
        
        if tags:
            features = [f for f in features if any(t in f.tags for t in tags)]
        
        return features
    
    def search_features(self, query: str) -> List[Feature]:
        """Search features by name or description."""
        query_lower = query.lower()
        return [
            f for f in self.features.values()
            if query_lower in f.name.lower() or
            query_lower in f.description.lower() or
            any(query_lower in t.lower() for t in f.tags)
        ]
    
    def create_feature_set(self, name: str, description: str,
                          feature_ids: List[str],
                          entity_type: str,
                          owner: str) -> FeatureSet:
        """Create a feature set."""
        feature_set_id = f"{entity_type}.{name}"
        
        # Validate all features exist
        missing = [fid for fid in feature_ids if fid not in self.features]
        if missing:
            raise ValueError(f"Features not found: {missing}")
        
        feature_set = FeatureSet(
            feature_set_id=feature_set_id,
            name=name,
            description=description,
            features=feature_ids,
            entity_type=entity_type,
            owner=owner,
            created_at=datetime.now()
        )
        
        self.feature_sets[feature_set_id] = feature_set
        return feature_set
    
    def get_feature_set(self, feature_set_id: str) -> Optional[FeatureSet]:
        """Get feature set by ID."""
        return self.feature_sets.get(feature_set_id)
    
    def compute_statistics(self, feature_id: str,
                          values: List[Any]) -> FeatureStatistics:
        """Compute statistics for feature values."""
        feature = self.features.get(feature_id)
        if not feature:
            raise ValueError(f"Feature {feature_id} not found")
        
        # Filter nulls
        non_null = [v for v in values if v is not None and not pd.isna(v)]
        null_count = len(values) - len(non_null)
        
        stats = FeatureStatistics(
            feature_id=feature_id,
            entity_count=len(values),
            null_count=null_count
        )
        
        if feature.feature_type == FeatureType.NUMERIC and non_null:
            arr = np.array(non_null, dtype=float)
            stats.mean = float(np.mean(arr))
            stats.std = float(np.std(arr))
            stats.min = float(np.min(arr))
            stats.max = float(np.max(arr))
        
        elif feature.feature_type == FeatureType.CATEGORICAL and non_null:
            value_counts = pd.Series(non_null).value_counts().head(5).to_dict()
            stats.top_values = {str(k): int(v) for k, v in value_counts.items()}
        
        self.statistics[feature_id] = stats
        return stats


class FeatureStorage:
    """Storage backend for feature values."""
    
    def __init__(self):
        self.offline_store: Dict[str, Dict[str, FeatureValue]] = {}  # entity_id -> feature_id -> value
        self.online_store: Dict[str, Dict[str, FeatureValue]] = {}   # entity_id -> feature_id -> value
    
    def write(self, feature_values: List[FeatureValue],
             storage_type: FeatureStoreType = FeatureStoreType.OFFLINE):
        """Write feature values to storage."""
        store = self.online_store if storage_type == FeatureStoreType.ONLINE else self.offline_store
        
        for fv in feature_values:
            if fv.entity_id not in store:
                store[fv.entity_id] = {}
            
            store[fv.entity_id][fv.feature_id] = fv
    
    def read(self, entity_ids: List[str],
            feature_ids: List[str],
            storage_type: FeatureStoreType = FeatureStoreType.OFFLINE) -> pd.DataFrame:
        """Read feature values for entities."""
        store = self.online_store if storage_type == FeatureStoreType.ONLINE else self.offline_store
        
        data = []
        for entity_id in entity_ids:
            row = {'entity_id': entity_id}
            
            entity_features = store.get(entity_id, {})
            
            for feature_id in feature_ids:
                fv = entity_features.get(feature_id)
                row[feature_id] = fv.value if fv else None
            
            data.append(row)
        
        return pd.DataFrame(data)
    
    def get_latest(self, entity_id: str,
                  feature_ids: List[str],
                  storage_type: FeatureStoreType = FeatureStoreType.ONLINE) -> Dict[str, Any]:
        """Get latest feature values for entity."""
        store = self.online_store if storage_type == FeatureStoreType.ONLINE else self.offline_store
        
        entity_features = store.get(entity_id, {})
        
        return {
            fid: entity_features[fid].value if fid in entity_features else None
            for fid in feature_ids
        }


class FeatureEngine:
    """Engine for computing and serving features."""
    
    def __init__(self, registry: FeatureRegistry, storage: FeatureStorage):
        self.registry = registry
        self.storage = storage
    
    def compute_features(self, entity_df: pd.DataFrame,
                      feature_ids: List[str],
                      event_timestamp_col: str = None) -> List[FeatureValue]:
        """Compute features from raw data."""
        feature_values = []
        
        for feature_id in feature_ids:
            feature = self.registry.get_feature(feature_id)
            if not feature:
                continue
            
            # Apply transformation if defined
            if feature.transformation:
                values = self._apply_transformation(
                    entity_df, feature.transformation
                )
            else:
                # Direct column mapping
                col_name = feature.name
                if col_name in entity_df.columns:
                    values = entity_df[col_name].tolist()
                else:
                    values = [feature.default_value] * len(entity_df)
            
            # Create feature values
            for idx, row in entity_df.iterrows():
                entity_id = str(row.get('entity_id', idx))
                
                fv = FeatureValue(
                    feature_id=feature_id,
                    entity_id=entity_id,
                    value=values[idx] if idx < len(values) else feature.default_value,
                    timestamp=datetime.now(),
                    event_timestamp=row.get(event_timestamp_col) if event_timestamp_col else None
                )
                
                feature_values.append(fv)
        
        return feature_values
    
    def _apply_transformation(self, df: pd.DataFrame,
                             transformation: str) -> List:
        """Apply transformation to DataFrame."""
        # Simple transformation evaluation
        # In production, use safer evaluation methods
        try:
            result = eval(transformation, {"df": df, "np": np, "pd": pd})
            return result.tolist() if hasattr(result, 'tolist') else list(result)
        except:
            return [None] * len(df)
    
    def get_training_data(self, feature_set_id: str,
                         entity_ids: List[str] = None,
                         start_date: datetime = None,
                         end_date: datetime = None) -> pd.DataFrame:
        """Get training data from feature set."""
        feature_set = self.registry.get_feature_set(feature_set_id)
        if not feature_set:
            raise ValueError(f"Feature set {feature_set_id} not found")
        
        # Read from offline store
        if entity_ids is None:
            # Get all entities
            entity_ids = list(self.storage.offline_store.keys())
        
        df = self.storage.read(
            entity_ids,
            feature_set.features,
            FeatureStoreType.OFFLINE
        )
        
        return df
    
    def get_online_features(self, entity_id: str,
                           feature_ids: List[str]) -> Dict[str, Any]:
        """Get real-time features for online serving."""
        return self.storage.get_latest(
            entity_id,
            feature_ids,
            FeatureStoreType.ONLINE
        )


class PointInTimeJoin:
    """Perform point-in-time joins for features."""
    
    @staticmethod
    def join(entity_df: pd.DataFrame,
            feature_df: pd.DataFrame,
            entity_id_col: str = 'entity_id',
            timestamp_col: str = 'timestamp',
            feature_timestamp_col: str = 'event_timestamp') -> pd.DataFrame:
        """
        Perform point-in-time join to get feature values as of entity timestamps.
        
        This prevents data leakage by only using features available at prediction time.
        """
        # Sort by timestamp
        entity_df = entity_df.sort_values(timestamp_col)
        feature_df = feature_df.sort_values(feature_timestamp_col)
        
        # For each entity, find the latest feature value before the entity timestamp
        result_rows = []
        
        for _, entity_row in entity_df.iterrows():
            entity_id = entity_row[entity_id_col]
            entity_time = entity_row[timestamp_col]
            
            # Find features for this entity before entity_time
            entity_features = feature_df[
                (feature_df[entity_id_col] == entity_id) &
                (feature_df[feature_timestamp_col] <= entity_time)
            ]
            
            if len(entity_features) > 0:
                # Get latest
                latest_feature = entity_features.iloc[-1]
                
                # Merge
                merged = {**entity_row.to_dict(), **latest_feature.to_dict()}
                result_rows.append(merged)
            else:
                # No feature available at this time
                result_rows.append(entity_row.to_dict())
        
        return pd.DataFrame(result_rows)


class FeatureMonitor:
    """Monitor feature quality and drift."""
    
    def __init__(self, registry: FeatureRegistry, storage: FeatureStorage):
        self.registry = registry
        self.storage = storage
        self.drift_alerts: List[Dict] = []
    
    def detect_feature_drift(self, feature_id: str,
                            reference_values: List[Any],
                            current_values: List[Any],
                            threshold: float = 0.05) -> bool:
        """Detect drift in feature values."""
        feature = self.registry.get_feature(feature_id)
        if not feature:
            return False
        
        if feature.feature_type == FeatureType.NUMERIC:
            try:
                from scipy import stats
                
                statistic, p_value = stats.ks_2samp(
                    [v for v in reference_values if v is not None],
                    [v for v in current_values if v is not None]
                )
                
                is_drift = p_value < threshold
                
                if is_drift:
                    self.drift_alerts.append({
                        'feature_id': feature_id,
                        'drift_type': 'distribution',
                        'p_value': p_value,
                        'detected_at': datetime.now()
                    })
                
                return is_drift
            except:
                return False
        
        return False


# Global instances
feature_registry = FeatureRegistry()
feature_storage = FeatureStorage()
feature_engine = FeatureEngine(feature_registry, feature_storage)
feature_monitor = FeatureMonitor(feature_registry, feature_storage)


# Convenience functions
def register_new_feature(name: str, entity_type: str,
                        feature_type: FeatureType,
                        data_type: str,
                        description: str = "") -> Feature:
    """Quick function to register feature."""
    return feature_registry.register_feature(
        name=name,
        description=description,
        feature_type=feature_type,
        entity_type=entity_type,
        data_type=data_type
    )


def compute_and_store(entity_df: pd.DataFrame,
                     feature_ids: List[str],
                     online: bool = False) -> None:
    """Quick function to compute and store features."""
    values = feature_engine.compute_features(entity_df, feature_ids)
    storage_type = FeatureStoreType.ONLINE if online else FeatureStoreType.OFFLINE
    feature_storage.write(values, storage_type)


def get_training_dataset(feature_set_id: str) -> pd.DataFrame:
    """Quick function to get training data."""
    return feature_engine.get_training_data(feature_set_id)

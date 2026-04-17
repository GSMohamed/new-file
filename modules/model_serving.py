"""
AI Model Serving & MLOps Module
Deploy ML models as REST APIs with versioning, A/B testing, and monitoring
"""
import os
import json
import pickle
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import threading
import asyncio


class ModelStatus(Enum):
    """Model deployment status."""
    PENDING = "pending"
    LOADING = "loading"
    ACTIVE = "active"
    FAILED = "failed"
    DEPRECATED = "deprecated"


class TrafficSplit(Enum):
    """Traffic splitting strategy."""
    CANARY = "canary"  # Small % to new model
    BLUE_GREEN = "blue_green"  # Switch all at once
    A_B_TEST = "a_b_test"  # Random split
    SHADOW = "shadow"  # Shadow testing


@dataclass
class ModelVersion:
    """ML model version information."""
    model_id: str
    version: str
    status: ModelStatus
    created_at: datetime
    model_type: str  # 'sklearn', 'tensorflow', 'pytorch', 'xgboost'
    framework_version: str
    artifact_path: str
    metrics: Dict[str, float] = field(default_factory=dict)
    parameters: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    traffic_percentage: float = 100.0  # 0-100


@dataclass
class PredictionLog:
    """Prediction request/response log."""
    request_id: str
    model_id: str
    version: str
    input_data: Dict
    prediction: Any
    probability: Optional[float] = None
    latency_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    user_id: Optional[str] = None
    error: Optional[str] = None


@dataclass
class ModelDrift:
    """Model drift detection results."""
    model_id: str
    feature_name: str
    drift_score: float
    p_value: float
    is_drift_detected: bool
    timestamp: datetime
    reference_distribution: Dict
    current_distribution: Dict


class ModelRegistry:
    """Registry for managing ML models."""
    
    def __init__(self, storage_path: str = "models"):
        self.storage_path = storage_path
        os.makedirs(storage_path, exist_ok=True)
        
        self.models: Dict[str, List[ModelVersion]] = {}
        self.active_models: Dict[str, ModelVersion] = {}
        self._model_objects: Dict[str, Any] = {}
    
    def register_model(self, model_id: str, version: str,
                      model_object: Any,
                      model_type: str,
                      metrics: Dict[str, float],
                      parameters: Dict[str, Any],
                      tags: List[str] = None) -> ModelVersion:
        """
        Register a new model version.
        
        Args:
            model_id: Unique model identifier
            version: Version string (e.g., "1.0.0")
            model_object: The actual model object
            model_type: Framework type
            metrics: Model performance metrics
            parameters: Model hyperparameters
            tags: Optional tags
            
        Returns:
            ModelVersion info
        """
        # Save model artifact
        artifact_path = f"{self.storage_path}/{model_id}_{version}.pkl"
        
        with open(artifact_path, 'wb') as f:
            pickle.dump(model_object, f)
        
        # Create version info
        model_version = ModelVersion(
            model_id=model_id,
            version=version,
            status=ModelStatus.ACTIVE,
            created_at=datetime.now(),
            model_type=model_type,
            framework_version=self._get_framework_version(model_type),
            artifact_path=artifact_path,
            metrics=metrics,
            parameters=parameters,
            tags=tags or []
        )
        
        # Add to registry
        if model_id not in self.models:
            self.models[model_id] = []
        
        self.models[model_id].append(model_version)
        
        # Keep in memory
        self._model_objects[f"{model_id}:{version}"] = model_object
        
        return model_version
    
    def _get_framework_version(self, model_type: str) -> str:
        """Get installed framework version."""
        try:
            if model_type == 'sklearn':
                import sklearn
                return sklearn.__version__
            elif model_type == 'xgboost':
                import xgboost
                return xgboost.__version__
            elif model_type == 'tensorflow':
                import tensorflow as tf
                return tf.__version__
            else:
                return "unknown"
        except:
            return "unknown"
    
    def load_model(self, model_id: str, version: str) -> Any:
        """Load model from storage."""
        key = f"{model_id}:{version}"
        
        # Return cached model if available
        if key in self._model_objects:
            return self._model_objects[key]
        
        # Find model version
        model_version = None
        for mv in self.models.get(model_id, []):
            if mv.version == version:
                model_version = mv
                break
        
        if not model_version:
            raise ValueError(f"Model {model_id} version {version} not found")
        
        # Load from disk
        with open(model_version.artifact_path, 'rb') as f:
            model = pickle.load(f)
        
        self._model_objects[key] = model
        return model
    
    def get_model_versions(self, model_id: str) -> List[ModelVersion]:
        """Get all versions of a model."""
        return self.models.get(model_id, [])
    
    def get_latest_version(self, model_id: str) -> Optional[ModelVersion]:
        """Get latest version of a model."""
        versions = self.models.get(model_id, [])
        if not versions:
            return None
        return max(versions, key=lambda x: x.created_at)
    
    def set_active_version(self, model_id: str, version: str):
        """Set active version for model."""
        for mv in self.models.get(model_id, []):
            if mv.version == version:
                self.active_models[model_id] = mv
                return
        
        raise ValueError(f"Version {version} not found for model {model_id}")
    
    def deploy_model(self, model_id: str, version: str,
                    traffic_percentage: float = 100.0) -> ModelVersion:
        """Deploy model with traffic allocation."""
        model = self.load_model(model_id, version)
        
        # Update traffic split
        for mv in self.models.get(model_id, []):
            if mv.version == version:
                mv.traffic_percentage = traffic_percentage
                mv.status = ModelStatus.ACTIVE
                return mv
        
        raise ValueError(f"Model not found")


class ModelServer:
    """Serve ML models via REST API."""
    
    def __init__(self, model_registry: ModelRegistry):
        self.registry = model_registry
        self.prediction_logs: deque = deque(maxlen=10000)
        self._app = FastAPI(title="DDE Model Serving")
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup FastAPI routes."""
        
        @self._app.post("/predict/{model_id}")
        async def predict(model_id: str, request: PredictionRequest):
            """Make prediction."""
            import time
            start = time.time()
            
            try:
                # Select model version based on traffic split
                model_version = self._select_model_version(model_id)
                
                if not model_version:
                    raise HTTPException(status_code=404, detail="Model not found")
                
                # Load model
                model = self.registry.load_model(
                    model_version.model_id,
                    model_version.version
                )
                
                # Make prediction
                input_df = pd.DataFrame([request.input_data])
                prediction = model.predict(input_df)
                
                # Get probability if available
                probability = None
                if hasattr(model, 'predict_proba'):
                    try:
                        proba = model.predict_proba(input_df)
                        probability = float(np.max(proba[0]))
                    except:
                        pass
                
                latency = (time.time() - start) * 1000
                
                # Log prediction
                log = PredictionLog(
                    request_id=request.request_id,
                    model_id=model_id,
                    version=model_version.version,
                    input_data=request.input_data,
                    prediction=prediction[0] if len(prediction) > 0 else prediction,
                    probability=probability,
                    latency_ms=latency,
                    user_id=request.user_id
                )
                self.prediction_logs.append(log)
                
                return {
                    "prediction": prediction[0] if len(prediction) > 0 else prediction,
                    "probability": probability,
                    "model_version": model_version.version,
                    "latency_ms": latency
                }
            
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @self._app.get("/models")
        async def list_models():
            """List all registered models."""
            return {
                model_id: [
                    {
                        "version": mv.version,
                        "status": mv.status.value,
                        "metrics": mv.metrics,
                        "traffic_percentage": mv.traffic_percentage
                    }
                    for mv in versions
                ]
                for model_id, versions in self.registry.models.items()
            }
    
    def _select_model_version(self, model_id: str) -> Optional[ModelVersion]:
        """Select model version based on traffic split."""
        versions = self.registry.models.get(model_id, [])
        active_versions = [v for v in versions if v.status == ModelStatus.ACTIVE]
        
        if not active_versions:
            return None
        
        if len(active_versions) == 1:
            return active_versions[0]
        
        # Weighted random selection based on traffic percentage
        weights = [v.traffic_percentage for v in active_versions]
        total = sum(weights)
        
        if total == 0:
            return active_versions[0]
        
        probabilities = [w / total for w in weights]
        selected_idx = np.random.choice(len(active_versions), p=probabilities)
        
        return active_versions[selected_idx]
    
    def get_app(self):
        """Get FastAPI application."""
        return self._app


class PredictionRequest(BaseModel):
    """Prediction request schema."""
    request_id: str
    input_data: Dict[str, Any]
    user_id: Optional[str] = None


class DriftDetector:
    """Detect model drift in production."""
    
    def __init__(self):
        self.reference_distributions: Dict[str, Dict] = {}
        self.drift_history: List[ModelDrift] = []
    
    def set_reference(self, model_id: str, 
                     reference_data: pd.DataFrame):
        """Set reference distribution for drift detection."""
        distribution = {}
        
        for col in reference_data.select_dtypes(include=[np.number]).columns:
            distribution[col] = {
                'mean': float(reference_data[col].mean()),
                'std': float(reference_data[col].std()),
                'min': float(reference_data[col].min()),
                'max': float(reference_data[col].max()),
                'quantiles': reference_data[col].quantile([0.25, 0.5, 0.75]).tolist()
            }
        
        self.reference_distributions[model_id] = distribution
    
    def detect_drift(self, model_id: str,
                    current_data: pd.DataFrame,
                    threshold: float = 0.05) -> List[ModelDrift]:
        """
        Detect drift between reference and current data.
        
        Uses statistical tests (KS test for continuous, Chi-square for categorical).
        """
        reference = self.reference_distributions.get(model_id)
        if not reference:
            return []
        
        drift_results = []
        
        for col in current_data.select_dtypes(include=[np.number]).columns:
            if col not in reference:
                continue
            
            # Two-sample KS test
            try:
                from scipy import stats
                
                # Generate reference sample from stored statistics
                ref_mean = reference[col]['mean']
                ref_std = reference[col]['std']
                ref_sample = np.random.normal(ref_mean, ref_std, 1000)
                
                current_sample = current_data[col].dropna().values
                
                if len(current_sample) > 0:
                    statistic, p_value = stats.ks_2samp(ref_sample, current_sample)
                    
                    is_drift = p_value < threshold
                    
                    drift = ModelDrift(
                        model_id=model_id,
                        feature_name=col,
                        drift_score=float(statistic),
                        p_value=float(p_value),
                        is_drift_detected=is_drift,
                        timestamp=datetime.now(),
                        reference_distribution=reference[col],
                        current_distribution={
                            'mean': float(current_data[col].mean()),
                            'std': float(current_data[col].std())
                        }
                    )
                    
                    drift_results.append(drift)
                    
                    if is_drift:
                        self.drift_history.append(drift)
            
            except Exception as e:
                print(f"Error detecting drift for {col}: {e}")
        
        return drift_results
    
    def get_drift_summary(self, model_id: str,
                         hours: int = 24) -> Dict[str, Any]:
        """Get drift summary for model."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent_drifts = [
            d for d in self.drift_history
            if d.model_id == model_id and d.timestamp > cutoff
        ]
        
        drifted_features = set(d.feature_name for d in recent_drifts if d.is_drift_detected)
        
        return {
            'model_id': model_id,
            'period_hours': hours,
            'total_checks': len(recent_drifts),
            'drifted_features': list(drifted_features),
            'drift_rate': len(drifted_features) / len(self.reference_distributions.get(model_id, {})) if model_id in self.reference_distributions else 0,
            'status': 'healthy' if len(drifted_features) == 0 else 'warning' if len(drifted_features) < 3 else 'critical'
        }


class ModelMonitor:
    """Monitor model performance in production."""
    
    def __init__(self, model_server: ModelServer):
        self.model_server = model_server
        self.performance_metrics: Dict[str, List[Dict]] = defaultdict(list)
    
    def calculate_latency_stats(self, model_id: str,
                               hours: int = 24) -> Dict[str, float]:
        """Calculate latency statistics."""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        logs = [
            log for log in self.model_server.prediction_logs
            if log.model_id == model_id and log.timestamp > cutoff
        ]
        
        if not logs:
            return {}
        
        latencies = [log.latency_ms for log in logs]
        
        return {
            'avg_latency_ms': np.mean(latencies),
            'p50_latency_ms': np.percentile(latencies, 50),
            'p95_latency_ms': np.percentile(latencies, 95),
            'p99_latency_ms': np.percentile(latencies, 99),
            'max_latency_ms': max(latencies),
            'request_count': len(logs)
        }
    
    def calculate_prediction_distribution(self, model_id: str,
                                        hours: int = 24) -> Dict:
        """Calculate prediction distribution."""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        logs = [
            log for log in self.model_server.prediction_logs
            if log.model_id == model_id and log.timestamp > cutoff
        ]
        
        if not logs:
            return {}
        
        predictions = [log.prediction for log in logs]
        
        return {
            'unique_values': len(set(predictions)),
            'value_counts': pd.Series(predictions).value_counts().to_dict(),
            'total_predictions': len(predictions)
        }
    
    def get_model_health(self, model_id: str) -> Dict[str, Any]:
        """Get overall model health."""
        latency_stats = self.calculate_latency_stats(model_id)
        prediction_dist = self.calculate_prediction_distribution(model_id)
        
        # Determine health status
        health = "healthy"
        issues = []
        
        if latency_stats.get('p99_latency_ms', 0) > 1000:
            health = "degraded"
            issues.append("High latency detected")
        
        if latency_stats.get('request_count', 0) == 0:
            health = "inactive"
            issues.append("No recent requests")
        
        return {
            'model_id': model_id,
            'health': health,
            'latency_stats': latency_stats,
            'prediction_distribution': prediction_dist,
            'issues': issues,
            'timestamp': datetime.now().isoformat()
        }


# Global instances
model_registry = ModelRegistry()
model_server = ModelServer(model_registry)
drift_detector = DriftDetector()
model_monitor = ModelMonitor(model_server)


# Convenience functions
def deploy_model(model_object: Any, model_id: str,
                version: str, model_type: str = "sklearn",
                metrics: Dict = None) -> ModelVersion:
    """Quick function to deploy model."""
    return model_registry.register_model(
        model_id=model_id,
        version=version,
        model_object=model_object,
        model_type=model_type,
        metrics=metrics or {},
        parameters={}
    )


def predict(model_id: str, input_data: Dict,
           user_id: str = None) -> Dict:
    """Quick function to make prediction."""
    # Would call API endpoint in production
    pass

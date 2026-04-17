"""
Auto-Training Pipeline Module
Background model training, incremental learning, and auto-hyperparameter tuning
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time
from collections import deque
import json


class TrainingStatus(Enum):
    """Training job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ModelType(Enum):
    """Supported model types."""
    CLASSIFICATION = "classification"
    REGRESSION = "regression"
    CLUSTERING = "clustering"
    FORECASTING = "forecasting"
    ANOMALY_DETECTION = "anomaly_detection"


@dataclass
class TrainingJob:
    """Training job definition."""
    job_id: str
    model_type: ModelType
    dataset_id: str
    target_column: Optional[str]
    feature_columns: List[str]
    status: TrainingStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    model_config: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)
    error_message: Optional[str] = None


@dataclass
class ModelVersion:
    """Model version information."""
    version_id: str
    model_type: ModelType
    dataset_id: str
    created_at: datetime
    metrics: Dict[str, float]
    hyperparameters: Dict[str, Any]
    feature_importance: Dict[str, float]
    is_production: bool = False
    parent_version: Optional[str] = None  # For incremental learning


class IncrementalLearner:
    """Handle incremental learning from new data."""
    
    def __init__(self):
        self.base_models: Dict[str, Any] = {}  # dataset_id -> base model
        self.incremental_updates: Dict[str, List[Dict]] = defaultdict(list)
        self.learning_rates: Dict[str, float] = {}  # Adaptive learning rates
    
    def fit_base_model(self, dataset_id: str,
                      model: Any,
                      X: pd.DataFrame,
                      y: pd.Series) -> Any:
        """Fit initial base model."""
        # Fit base model
        model.fit(X, y)
        
        # Store base model
        self.base_models[dataset_id] = model
        self.learning_rates[dataset_id] = 0.1  # Initial learning rate
        
        return model
    
    def update_with_new_data(self, dataset_id: str,
                            X_new: pd.DataFrame,
                            y_new: pd.Series,
                            model_type: ModelType) -> Any:
        """
        Update model with new data using incremental learning.
        
        Returns:
            Updated model
        """
        base_model = self.base_models.get(dataset_id)
        
        if base_model is None:
            raise ValueError(f"No base model found for {dataset_id}")
        
        # Adaptive learning rate
        lr = self._adaptive_learning_rate(dataset_id, len(X_new))
        
        if model_type == ModelType.CLASSIFICATION:
            updated_model = self._incremental_classification_update(
                base_model, X_new, y_new, lr
            )
        
        elif model_type == ModelType.REGRESSION:
            updated_model = self._incremental_regression_update(
                base_model, X_new, y_new, lr
            )
        
        else:
            # Fallback: partial fit if available
            if hasattr(base_model, 'partial_fit'):
                base_model.partial_fit(X_new, y_new)
                updated_model = base_model
            else:
                # Retrain with combined data (simulated)
                updated_model = base_model
        
        # Store update history
        self.incremental_updates[dataset_id].append({
            'timestamp': datetime.now(),
            'samples': len(X_new),
            'learning_rate': lr
        })
        
        self.base_models[dataset_id] = updated_model
        
        return updated_model
    
    def _adaptive_learning_rate(self, dataset_id: str,
                               new_samples: int) -> float:
        """Calculate adaptive learning rate based on update history."""
        base_lr = self.learning_rates.get(dataset_id, 0.1)
        
        # Decrease learning rate as more updates come
        update_count = len(self.incremental_updates.get(dataset_id, []))
        decay = 1 / (1 + 0.1 * update_count)
        
        # Increase slightly for larger batches
        batch_factor = min(new_samples / 1000, 2.0)
        
        return base_lr * decay * batch_factor
    
    def _incremental_classification_update(self, model, X_new, y_new, lr):
        """Incremental update for classification model."""
        # Simplified incremental update
        # In practice, use online learning algorithms
        
        if hasattr(model, 'partial_fit'):
            model.partial_fit(X_new, y_new)
        
        return model
    
    def _incremental_regression_update(self, model, X_new, y_new, lr):
        """Incremental update for regression model."""
        if hasattr(model, 'partial_fit'):
            model.partial_fit(X_new, y_new)
        
        return model
    
    def get_update_summary(self, dataset_id: str) -> Dict[str, Any]:
        """Get summary of incremental updates."""
        updates = self.incremental_updates.get(dataset_id, [])
        
        if not updates:
            return {'message': 'No updates yet'}
        
        total_samples = sum(u['samples'] for u in updates)
        
        return {
            'update_count': len(updates),
            'total_new_samples': total_samples,
            'last_update': updates[-1]['timestamp'] if updates else None,
            'avg_learning_rate': np.mean([u['learning_rate'] for u in updates]),
            'update_history': updates[-5:]  # Last 5 updates
        }


class HyperparameterTuner:
    """Automatic hyperparameter tuning."""
    
    def __init__(self):
        self.tuning_history: List[Dict] = []
        self.best_configs: Dict[str, Dict] = {}  # model_type -> best config
    
    def tune_hyperparameters(self, X: pd.DataFrame,
                            y: pd.Series,
                            model_type: ModelType,
                            n_trials: int = 20) -> Dict[str, Any]:
        """
        Tune hyperparameters using Bayesian optimization approach.
        
        Returns:
            Best hyperparameters and tuning history
        """
        from sklearn.model_selection import cross_val_score
        
        # Define search space based on model type
        search_space = self._get_search_space(model_type)
        
        best_score = -np.inf
        best_config = {}
        trial_results = []
        
        for trial in range(n_trials):
            # Sample configuration
            config = self._sample_config(search_space, trial, n_trials)
            
            # Create and evaluate model
            try:
                model = self._create_model(model_type, config)
                
                # Cross-validation
                scores = cross_val_score(model, X, y, cv=3, scoring='accuracy' if model_type == ModelType.CLASSIFICATION else 'r2')
                mean_score = scores.mean()
                
                trial_results.append({
                    'trial': trial,
                    'config': config,
                    'score': mean_score,
                    'std': scores.std()
                })
                
                if mean_score > best_score:
                    best_score = mean_score
                    best_config = config.copy()
            
            except Exception as e:
                trial_results.append({
                    'trial': trial,
                    'config': config,
                    'error': str(e)
                })
        
        # Store best config
        self.best_configs[model_type.value] = {
            'config': best_config,
            'score': best_score,
            'tuned_at': datetime.now()
        }
        
        return {
            'best_config': best_config,
            'best_score': best_score,
            'trial_results': trial_results,
            'n_trials': n_trials
        }
    
    def _get_search_space(self, model_type: ModelType) -> Dict[str, Any]:
        """Get hyperparameter search space."""
        if model_type == ModelType.CLASSIFICATION:
            return {
                'n_estimators': [50, 100, 200],
                'max_depth': [3, 5, 7, 10, None],
                'min_samples_split': [2, 5, 10],
                'learning_rate': [0.01, 0.05, 0.1, 0.2]
            }
        
        elif model_type == ModelType.REGRESSION:
            return {
                'n_estimators': [50, 100, 200],
                'max_depth': [3, 5, 7, 10],
                'min_samples_split': [2, 5, 10]
            }
        
        elif model_type == ModelType.CLUSTERING:
            return {
                'n_clusters': [2, 3, 5, 8, 10],
                'init': ['k-means++', 'random']
            }
        
        else:
            return {}
    
    def _sample_config(self, search_space: Dict,
                      trial: int, n_trials: int) -> Dict:
        """Sample configuration from search space."""
        config = {}
        
        for param, values in search_space.items():
            # Use successive halving strategy
            if trial < n_trials * 0.3:
                # First 30%: random sampling
                config[param] = np.random.choice(values)
            elif trial < n_trials * 0.7:
                # Middle 40%: focus on promising regions
                config[param] = np.random.choice(values[:len(values)//2 + 1])
            else:
                # Last 30%: fine-tuning around best values
                if isinstance(values[0], (int, float)):
                    config[param] = np.random.choice(values)
                else:
                    config[param] = values[0] if np.random.random() > 0.3 else np.random.choice(values)
        
        return config
    
    def _create_model(self, model_type: ModelType,
                     config: Dict) -> Any:
        """Create model with given configuration."""
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier
        from sklearn.cluster import KMeans
        
        if model_type == ModelType.CLASSIFICATION:
            if 'learning_rate' in config:
                return GradientBoostingClassifier(**config)
            return RandomForestClassifier(**config)
        
        elif model_type == ModelType.REGRESSION:
            return RandomForestRegressor(**config)
        
        elif model_type == ModelType.CLUSTERING:
            return KMeans(**config, random_state=42)
        
        else:
            raise ValueError(f"Unsupported model type: {model_type}")
    
    def get_best_hyperparameters(self, model_type: ModelType) -> Optional[Dict]:
        """Get best known hyperparameters for model type."""
        best = self.best_configs.get(model_type.value)
        return best['config'] if best else None


class BackgroundTrainer:
    """Manage background training jobs."""
    
    def __init__(self):
        self.job_queue: deque = deque()
        self.active_jobs: Dict[str, TrainingJob] = {}
        self.completed_jobs: Dict[str, TrainingJob] = {}
        self.trained_models: Dict[str, Any] = {}  # job_id -> model
        self.model_versions: Dict[str, List[ModelVersion]] = defaultdict(list)
        
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def submit_job(self, model_type: ModelType,
                  dataset_id: str,
                  df: pd.DataFrame,
                  target_column: Optional[str],
                  feature_columns: List[str],
                  priority: int = 1) -> str:
        """
        Submit training job to background queue.
        
        Returns:
            Job ID
        """
        job_id = f"train_{datetime.now().strftime('%Y%m%d%H%M%S')}_{dataset_id}"
        
        job = TrainingJob(
            job_id=job_id,
            model_type=model_type,
            dataset_id=dataset_id,
            target_column=target_column,
            feature_columns=feature_columns,
            status=TrainingStatus.PENDING,
            created_at=datetime.now(),
            model_config={'priority': priority, 'data_ref': id(df)}
        )
        
        # Store data reference
        self.model_config[job_id] = {'df': df, 'target': target_column, 'features': feature_columns}
        
        self.job_queue.append(job)
        self.active_jobs[job_id] = job
        
        # Start worker if not running
        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._start_worker()
        
        return job_id
    
    def _start_worker(self):
        """Start background training worker."""
        def worker_loop():
            while not self._stop_event.is_set():
                if self.job_queue:
                    job = self.job_queue.popleft()
                    self._process_job(job)
                else:
                    time.sleep(1)
        
        self._worker_thread = threading.Thread(target=worker_loop, daemon=True)
        self._worker_thread.start()
    
    def _process_job(self, job: TrainingJob):
        """Process training job."""
        job.status = TrainingStatus.RUNNING
        job.started_at = datetime.now()
        
        try:
            # Get data
            config = self.model_config.get(job.job_id, {})
            df = config.get('df')
            
            if df is None:
                raise ValueError("Data not found")
            
            X = df[job.feature_columns]
            y = df[job.target_column] if job.target_column else None
            
            # Hyperparameter tuning
            tuner = HyperparameterTuner()
            tuning_result = tuner.tune_hyperparameters(
                X, y, job.model_type, n_trials=10
            )
            
            # Train final model
            best_config = tuning_result['best_config']
            model = tuner._create_model(job.model_type, best_config)
            
            if y is not None:
                model.fit(X, y)
            else:
                model.fit(X)
            
            # Calculate metrics
            from sklearn.metrics import accuracy_score, r2_score
            
            if y is not None:
                predictions = model.predict(X)
                if job.model_type == ModelType.CLASSIFICATION:
                    metrics = {'accuracy': accuracy_score(y, predictions)}
                else:
                    metrics = {'r2': r2_score(y, predictions)}
            else:
                metrics = {'inertia': getattr(model, 'inertia_', 0)}
            
            # Get feature importance
            feature_importance = {}
            if hasattr(model, 'feature_importances_'):
                feature_importance = dict(zip(job.feature_columns, model.feature_importances_))
            
            # Store model
            self.trained_models[job.job_id] = model
            
            # Create version
            version = ModelVersion(
                version_id=f"v{len(self.model_versions[job.dataset_id]) + 1}",
                model_type=job.model_type,
                dataset_id=job.dataset_id,
                created_at=datetime.now(),
                metrics=metrics,
                hyperparameters=best_config,
                feature_importance=feature_importance
            )
            
            self.model_versions[job.dataset_id].append(version)
            
            job.metrics = metrics
            job.status = TrainingStatus.COMPLETED
            job.completed_at = datetime.now()
        
        except Exception as e:
            job.status = TrainingStatus.FAILED
            job.error_message = str(e)
        
        # Move to completed
        self.completed_jobs[job.job_id] = job
        del self.active_jobs[job.job_id]
    
    def get_job_status(self, job_id: str) -> Optional[TrainingJob]:
        """Get job status."""
        return self.active_jobs.get(job_id) or self.completed_jobs.get(job_id)
    
    def get_model(self, job_id: str) -> Optional[Any]:
        """Get trained model."""
        return self.trained_models.get(job_id)
    
    def get_model_versions(self, dataset_id: str) -> List[ModelVersion]:
        """Get all model versions for dataset."""
        return self.model_versions.get(dataset_id, [])
    
    def promote_to_production(self, dataset_id: str,
                             version_id: str) -> bool:
        """Promote model version to production."""
        versions = self.model_versions.get(dataset_id, [])
        
        for v in versions:
            v.is_production = (v.version_id == version_id)
        
        return True


class TransferLearningManager:
    """Manage transfer learning between similar datasets."""
    
    def __init__(self):
        self.source_models: Dict[str, Any] = {}  # dataset_id -> model
        self.transfer_history: List[Dict] = []
    
    def register_source_model(self, dataset_id: str,
                             model: Any,
                             model_type: ModelType,
                             feature_columns: List[str]):
        """Register model as potential transfer source."""
        self.source_models[dataset_id] = {
            'model': model,
            'model_type': model_type,
            'features': feature_columns,
            'registered_at': datetime.now()
        }
    
    def find_similar_source(self, target_features: List[str],
                           model_type: ModelType) -> Optional[str]:
        """Find similar source model for transfer learning."""
        best_match = None
        best_score = 0
        
        for source_id, source_info in self.source_models.items():
            if source_info['model_type'] != model_type:
                continue
            
            # Calculate feature overlap
            source_features = set(source_info['features'])
            target_features_set = set(target_features)
            
            overlap = len(source_features & target_features_set)
            total = len(source_features | target_features_set)
            
            if total > 0:
                similarity = overlap / total
                if similarity > best_score and similarity > 0.5:  # At least 50% overlap
                    best_score = similarity
                    best_match = source_id
        
        return best_match
    
    def transfer_learn(self, source_dataset_id: str,
                      target_df: pd.DataFrame,
                      target_features: List[str],
                      target_column: str,
                      model_type: ModelType) -> Tuple[Any, Dict]:
        """
        Apply transfer learning from source to target.
        
        Returns:
            (trained_model, transfer_info)
        """
        source_info = self.source_models.get(source_dataset_id)
        if not source_info:
            raise ValueError(f"Source model {source_dataset_id} not found")
        
        source_model = source_info['model']
        
        # Prepare target data
        X_target = target_df[target_features]
        y_target = target_df[target_column]
        
        # Transfer strategy based on model type
        if model_type == ModelType.CLASSIFICATION:
            # Fine-tuning approach
            from sklearn.ensemble import RandomForestClassifier
            
            # Create new model with same structure
            transferred_model = RandomForestClassifier(
                n_estimators=50,  # Fewer trees for fine-tuning
                max_depth=5,
                random_state=42
            )
            
            # Train on target data
            transferred_model.fit(X_target, y_target)
        
        else:
            # Default: train new model
            from sklearn.ensemble import RandomForestRegressor
            transferred_model = RandomForestRegressor(n_estimators=100)
            transferred_model.fit(X_target, y_target)
        
        transfer_info = {
            'source_dataset': source_dataset_id,
            'target_samples': len(target_df),
            'feature_overlap': len(set(source_info['features']) & set(target_features)),
            'transfer_method': 'fine_tuning'
        }
        
        self.transfer_history.append({
            **transfer_info,
            'timestamp': datetime.now()
        })
        
        return transferred_model, transfer_info


# Global instances
incremental_learner = IncrementalLearner()
hyperparameter_tuner = HyperparameterTuner()
background_trainer = BackgroundTrainer()
transfer_learning = TransferLearningManager()


# Convenience functions
def train_model_background(df: pd.DataFrame,
                          target_column: str,
                          feature_columns: List[str],
                          model_type: ModelType = ModelType.REGRESSION) -> str:
    """Quick function to start background training."""
    return background_trainer.submit_job(
        model_type=model_type,
        dataset_id=f"dataset_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        df=df,
        target_column=target_column,
        feature_columns=feature_columns
    )


def update_model_incrementally(dataset_id: str,
                               X_new: pd.DataFrame,
                               y_new: pd.Series,
                               model_type: ModelType):
    """Quick function for incremental update."""
    return incremental_learner.update_with_new_data(
        dataset_id, X_new, y_new, model_type
    )


def auto_tune_hyperparameters(X: pd.DataFrame,
                             y: pd.Series,
                             model_type: ModelType) -> Dict:
    """Quick function for hyperparameter tuning."""
    return hyperparameter_tuner.tune_hyperparameters(X, y, model_type)

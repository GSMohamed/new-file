"""
Auto-ML Suite Module
Automated feature engineering, hyperparameter tuning, model selection, and neural architecture search
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from collections import defaultdict
from sklearn.model_selection import cross_val_score, GridSearchCV, RandomizedSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression, Ridge, Lasso
from sklearn.metrics import accuracy_score, r2_score, mean_squared_error
import warnings
warnings.filterwarnings('ignore')


class MLTaskType(Enum):
    """ML task types."""
    CLASSIFICATION = "classification"
    REGRESSION = "regression"
    CLUSTERING = "clustering"
    FORECASTING = "forecasting"


class FeatureType(Enum):
    """Feature types for engineering."""
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"
    TEXT = "text"


@dataclass
class EngineeredFeature:
    """Generated feature."""
    feature_name: str
    base_columns: List[str]
    transformation: str
    feature_type: FeatureType
    importance_score: float
    correlation_with_target: float


@dataclass
class ModelCandidate:
    """Model candidate for selection."""
    model_name: str
    model: Any
    hyperparameters: Dict[str, Any]
    cv_score: float
    std_score: float
    training_time: float
    model_complexity: int


@dataclass
class AutoMLResult:
    """Auto-ML pipeline result."""
    task_type: MLTaskType
    best_model: Any
    best_hyperparameters: Dict[str, Any]
    best_score: float
    engineered_features: List[EngineeredFeature]
    all_candidates: List[ModelCandidate]
    feature_importance: Dict[str, float]
    training_duration: float
    generated_at: datetime


class AutomatedFeatureEngineer:
    """Automatically engineer features from raw data."""
    
    def __init__(self):
        self.generated_features: List[EngineeredFeature] = []
        self.transformation_library = self._build_transformation_library()
    
    def _build_transformation_library(self) -> Dict[str, Callable]:
        """Build library of feature transformations."""
        return {
            'log': lambda x: np.log1p(np.abs(x)) if x.min() >= 0 else np.log1p(x - x.min()),
            'sqrt': lambda x: np.sqrt(np.abs(x)),
            'square': lambda x: np.square(x),
            'zscore': lambda x: (x - x.mean()) / (x.std() + 1e-10),
            'binarize': lambda x: (x > x.median()).astype(int),
            'interaction': lambda x, y: x * y,
            'ratio': lambda x, y: x / (y + 1e-10),
            'difference': lambda x, y: x - y
        }
    
    def engineer_features(self, df: pd.DataFrame,
                         target_col: Optional[str] = None,
                         max_features: int = 50) -> pd.DataFrame:
        """Automatically engineer features."""
        df_new = df.copy()
        self.generated_features = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col and target_col in numeric_cols:
            numeric_cols.remove(target_col)
        
        # Mathematical transformations for numeric features
        for col in numeric_cols[:10]:  # Limit to prevent explosion
            for trans_name, trans_func in self.transformation_library.items():
                if trans_name in ['log', 'sqrt', 'square', 'zscore']:
                    try:
                        new_col_name = f"{col}_{trans_name}"
                        df_new[new_col_name] = trans_func(df[col])
                        
                        # Calculate importance
                        importance = 0.5
                        corr_with_target = 0
                        if target_col:
                            corr_with_target = df_new[new_col_name].corr(df[target_col])
                            importance = abs(corr_with_target)
                        
                        if importance > 0.1:  # Only keep useful features
                            self.generated_features.append(EngineeredFeature(
                                feature_name=new_col_name,
                                base_columns=[col],
                                transformation=trans_name,
                                feature_type=FeatureType.NUMERIC,
                                importance_score=importance,
                                correlation_with_target=corr_with_target
                            ))
                        else:
                            df_new.drop(columns=[new_col_name], inplace=True)
                    except:
                        pass
        
        # Interaction features
        for i, col1 in enumerate(numeric_cols[:5]):
            for col2 in numeric_cols[i+1:6]:
                for trans_name in ['interaction', 'ratio', 'difference']:
                    try:
                        trans_func = self.transformation_library[trans_name]
                        new_col_name = f"{col1}_{trans_name}_{col2}"
                        df_new[new_col_name] = trans_func(df[col1], df[col2])
                        
                        importance = 0.5
                        corr_with_target = 0
                        if target_col:
                            corr_with_target = df_new[new_col_name].corr(df[target_col])
                            importance = abs(corr_with_target)
                        
                        if importance > 0.1:
                            self.generated_features.append(EngineeredFeature(
                                feature_name=new_col_name,
                                base_columns=[col1, col2],
                                transformation=trans_name,
                                feature_type=FeatureType.NUMERIC,
                                importance_score=importance,
                                correlation_with_target=corr_with_target
                            ))
                        else:
                            df_new.drop(columns=[new_col_name], inplace=True)
                    except:
                        pass
        
        # Date/time features
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        for col in datetime_cols:
            df_new[f"{col}_year"] = df[col].dt.year
            df_new[f"{col}_month"] = df[col].dt.month
            df_new[f"{col}_day"] = df[col].dt.day
            df_new[f"{col}_dayofweek"] = df[col].dt.dayofweek
            df_new[f"{col}_quarter"] = df[col].dt.quarter
            
            self.generated_features.extend([
                EngineeredFeature(f"{col}_year", [col], 'year', FeatureType.DATETIME, 0.5, 0),
                EngineeredFeature(f"{col}_month", [col], 'month', FeatureType.DATETIME, 0.5, 0),
                EngineeredFeature(f"{col}_day", [col], 'day', FeatureType.DATETIME, 0.5, 0),
            ])
        
        # Keep only top features by importance
        if len(self.generated_features) > max_features:
            self.generated_features.sort(key=lambda x: x.importance_score, reverse=True)
            keep_features = [f.feature_name for f in self.generated_features[:max_features]]
            
            # Drop low importance features
            for f in self.generated_features[max_features:]:
                if f.feature_name in df_new.columns:
                    df_new.drop(columns=[f.feature_name], inplace=True)
        
        return df_new
    
    def get_feature_importance_ranking(self) -> List[EngineeredFeature]:
        """Get ranked list of engineered features."""
        return sorted(self.generated_features, key=lambda x: x.importance_score, reverse=True)


class HyperparameterTuner:
    """Automated hyperparameter tuning."""
    
    def __init__(self):
        self.search_spaces = self._define_search_spaces()
        self.tuning_history: List[Dict] = []
    
    def _define_search_spaces(self) -> Dict[str, Dict]:
        """Define hyperparameter search spaces."""
        return {
            'RandomForestClassifier': {
                'n_estimators': [50, 100, 200, 300],
                'max_depth': [3, 5, 7, 10, None],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4],
                'max_features': ['sqrt', 'log2', None]
            },
            'RandomForestRegressor': {
                'n_estimators': [50, 100, 200],
                'max_depth': [3, 5, 7, 10],
                'min_samples_split': [2, 5, 10]
            },
            'GradientBoostingClassifier': {
                'n_estimators': [50, 100, 200],
                'learning_rate': [0.01, 0.05, 0.1, 0.2],
                'max_depth': [3, 5, 7],
                'min_samples_split': [2, 5]
            },
            'LogisticRegression': {
                'C': [0.001, 0.01, 0.1, 1, 10, 100],
                'penalty': ['l1', 'l2'],
                'solver': ['liblinear', 'lbfgs']
            },
            'Ridge': {
                'alpha': [0.001, 0.01, 0.1, 1, 10, 100]
            },
            'Lasso': {
                'alpha': [0.001, 0.01, 0.1, 1, 10, 100]
            }
        }
    
    def tune_model(self, model: Any,
                  X: pd.DataFrame,
                  y: pd.Series,
                  cv_folds: int = 3,
                  n_iter: int = 20,
                  scoring: str = None) -> Tuple[Dict, float]:
        """Tune hyperparameters for a model."""
        model_name = type(model).__name__
        param_grid = self.search_spaces.get(model_name, {})
        
        if not param_grid:
            return {}, 0.0
        
        # Determine scoring
        if scoring is None:
            if y.dtype == 'object' or len(y.unique()) < 20:
                scoring = 'accuracy'
            else:
                scoring = 'r2'
        
        # Use RandomizedSearch for efficiency
        search = RandomizedSearchCV(
            model,
            param_grid,
            n_iter=min(n_iter, len(param_grid)),
            cv=cv_folds,
            scoring=scoring,
            n_jobs=-1,
            random_state=42
        )
        
        import time
        start_time = time.time()
        
        search.fit(X, y)
        
        duration = time.time() - start_time
        
        result = {
            'best_params': search.best_params_,
            'best_score': search.best_score_,
            'duration': duration,
            'model_name': model_name
        }
        
        self.tuning_history.append(result)
        
        return search.best_params_, search.best_score_
    
    def get_tuning_recommendations(self) -> List[str]:
        """Get recommendations based on tuning history."""
        if not self.tuning_history:
            return ["No tuning history available"]
        
        recommendations = []
        
        # Analyze which models performed best
        by_model = defaultdict(list)
        for result in self.tuning_history:
            by_model[result['model_name']].append(result['best_score'])
        
        best_model = max(by_model.items(), key=lambda x: np.mean(x[1]))
        recommendations.append(
            f"Best performing model: {best_model[0]} (avg score: {np.mean(best_model[1]):.3f})"
        )
        
        return recommendations


class ModelSelector:
    """Automatically select best model for task."""
    
    def __init__(self):
        self.candidates: List[ModelCandidate] = []
        self.feature_engineer = AutomatedFeatureEngineer()
        self.hyperparameter_tuner = HyperparameterTuner()
    
    def select_best_model(self, X: pd.DataFrame,
                         y: pd.Series,
                         task_type: MLTaskType,
                         time_limit_seconds: int = 300) -> AutoMLResult:
        """Run Auto-ML pipeline and select best model."""
        import time
        start_time = time.time()
        
        # Step 1: Feature Engineering
        X_engineered = self.feature_engineer.engineer_features(
            pd.concat([X, y.rename('target')], axis=1),
            target_col='target'
        )
        X_engineered = X_engineered.drop(columns=['target'])
        
        # Step 2: Define candidate models
        if task_type == MLTaskType.CLASSIFICATION:
            candidate_models = [
                ('RandomForest', RandomForestClassifier(random_state=42)),
                ('GradientBoosting', GradientBoostingClassifier(random_state=42)),
                ('LogisticRegression', LogisticRegression(random_state=42, max_iter=1000))
            ]
            scoring = 'accuracy'
        else:
            candidate_models = [
                ('RandomForest', RandomForestRegressor(random_state=42)),
                ('Ridge', Ridge()),
                ('Lasso', Lasso())
            ]
            scoring = 'r2'
        
        # Step 3: Evaluate and tune each candidate
        self.candidates = []
        
        for model_name, model in candidate_models:
            try:
                # Quick baseline evaluation
                baseline_scores = cross_val_score(model, X_engineered, y, cv=3, scoring=scoring)
                baseline_score = baseline_scores.mean()
                
                # Tune hyperparameters
                best_params, tuned_score = self.hyperparameter_tuner.tune_model(
                    model, X_engineered, y, n_iter=10
                )
                
                # Create tuned model
                tuned_model = model.__class__(**{**model.get_params(), **best_params})
                
                candidate = ModelCandidate(
                    model_name=model_name,
                    model=tuned_model,
                    hyperparameters=best_params,
                    cv_score=tuned_score,
                    std_score=baseline_scores.std(),
                    training_time=0,
                    model_complexity=len(best_params)
                )
                
                self.candidates.append(candidate)
                
                # Check time limit
                if time.time() - start_time > time_limit_seconds:
                    break
            
            except Exception as e:
                print(f"Error evaluating {model_name}: {e}")
                continue
        
        # Step 4: Select best model
        if not self.candidates:
            raise ValueError("No valid models found")
        
        best_candidate = max(self.candidates, key=lambda x: x.cv_score)
        
        # Calculate feature importance
        try:
            best_candidate.model.fit(X_engineered, y)
            if hasattr(best_candidate.model, 'feature_importances_'):
                feature_importance = dict(zip(X_engineered.columns, 
                                            best_candidate.model.feature_importances_))
            elif hasattr(best_candidate.model, 'coef_'):
                feature_importance = dict(zip(X_engineered.columns, 
                                            np.abs(best_candidate.model.coef_)))
            else:
                feature_importance = {}
        except:
            feature_importance = {}
        
        duration = time.time() - start_time
        
        return AutoMLResult(
            task_type=task_type,
            best_model=best_candidate.model,
            best_hyperparameters=best_candidate.hyperparameters,
            best_score=best_candidate.cv_score,
            engineered_features=self.feature_engineer.get_feature_importance_ranking(),
            all_candidates=self.candidates,
            feature_importance=feature_importance,
            training_duration=duration,
            generated_at=datetime.now()
        )
    
    def get_model_comparison_table(self) -> pd.DataFrame:
        """Get comparison table of all evaluated models."""
        if not self.candidates:
            return pd.DataFrame()
        
        data = []
        for candidate in self.candidates:
            data.append({
                'model_name': candidate.model_name,
                'cv_score': candidate.cv_score,
                'std': candidate.std_score,
                'complexity': candidate.model_complexity,
                'hyperparameters': str(candidate.hyperparameters)
            })
        
        return pd.DataFrame(data).sort_values('cv_score', ascending=False)


class NeuralArchitectureSearch:
    """Neural Architecture Search (simplified)."""
    
    def __init__(self):
        self.architecture_candidates: List[Dict] = []
    
    def search_architecture(self, input_shape: Tuple,
                         output_shape: Tuple,
                         task_type: str,
                         max_layers: int = 5) -> Dict:
        """Search for neural network architecture."""
        # Simplified NAS - define a few good architectures
        candidates = [
            {
                'name': 'SimpleDense',
                'layers': [
                    {'type': 'dense', 'units': 128, 'activation': 'relu'},
                    {'type': 'dropout', 'rate': 0.3},
                    {'type': 'dense', 'units': 64, 'activation': 'relu'},
                    {'type': 'output', 'units': output_shape[0]}
                ]
            },
            {
                'name': 'DeepDense',
                'layers': [
                    {'type': 'dense', 'units': 256, 'activation': 'relu'},
                    {'type': 'batch_norm'},
                    {'type': 'dense', 'units': 128, 'activation': 'relu'},
                    {'type': 'dropout', 'rate': 0.4},
                    {'type': 'dense', 'units': 64, 'activation': 'relu'},
                    {'type': 'output', 'units': output_shape[0]}
                ]
            },
            {
                'name': 'WideShallow',
                'layers': [
                    {'type': 'dense', 'units': 512, 'activation': 'relu'},
                    {'type': 'dropout', 'rate': 0.2},
                    {'type': 'output', 'units': output_shape[0]}
                ]
            }
        ]
        
        # In real implementation, would train and evaluate each
        # For now, return the deep architecture as "best"
        return candidates[1]


# Global instances
feature_engineer = AutomatedFeatureEngineer()
hyperparameter_tuner = HyperparameterTuner()
model_selector = ModelSelector()
nas_engine = NeuralArchitectureSearch()


# Convenience functions
def auto_engineer_features(df: pd.DataFrame,
                          target_col: str = None,
                          max_features: int = 50) -> pd.DataFrame:
    """Quick function for automated feature engineering."""
    return feature_engineer.engineer_features(df, target_col, max_features)


def run_auto_ml(X: pd.DataFrame,
               y: pd.Series,
               task_type: str = 'classification') -> AutoMLResult:
    """Quick function to run Auto-ML pipeline."""
    task = MLTaskType(task_type)
    return model_selector.select_best_model(X, y, task)


def tune_hyperparameters(model: Any,
                        X: pd.DataFrame,
                        y: pd.Series,
                        n_iter: int = 20) -> Tuple[Dict, float]:
    """Quick function for hyperparameter tuning."""
    return hyperparameter_tuner.tune_model(model, X, y, n_iter=n_iter)


def get_feature_ranking() -> List[EngineeredFeature]:
    """Quick function to get engineered feature ranking."""
    return feature_engineer.get_feature_importance_ranking()

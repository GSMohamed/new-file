"""
AutoML Module - Automated Machine Learning
Provides automated model selection, training, and evaluation
"""
import os
import json
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass
import warnings
warnings.filterwarnings('ignore')

# ML Libraries
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    mean_squared_error, mean_absolute_error, r2_score,
    classification_report, confusion_matrix
)

# Models
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression, Ridge, Lasso
from sklearn.svm import SVC, SVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.naive_bayes import GaussianNB
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from xgboost import XGBClassifier, XGBRegressor
from lightgbm import LGBMClassifier, LGBMRegressor


@dataclass
class ModelResult:
    """Stores model training results."""
    model_name: str
    model_type: str  # 'classification', 'regression', 'clustering'
    score: float
    params: Dict[str, Any]
    training_time: float
    predictions: Optional[np.ndarray] = None
    feature_importance: Optional[Dict[str, float]] = None
    metrics: Optional[Dict[str, float]] = None


class AutoML:
    """Automated Machine Learning for datasets."""
    
    def __init__(self):
        self.results = []
        self.best_model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        
    def detect_problem_type(self, df: pd.DataFrame, target_col: str) -> str:
        """Automatically detect if problem is classification or regression."""
        target = df[target_col]
        
        # If target is object/categorical or has few unique values -> classification
        if target.dtype == 'object' or target.nunique() < 10:
            return 'classification'
        
        # If target is numeric with many unique values -> regression
        if target.dtype in ['int64', 'float64']:
            if target.nunique() / len(target) > 0.1:  # More than 10% unique values
                return 'regression'
            else:
                return 'classification'
        
        return 'classification'
    
    def preprocess_data(self, df: pd.DataFrame, target_col: Optional[str] = None) -> Tuple[pd.DataFrame, Optional[pd.Series]]:
        """Preprocess data for modeling."""
        df = df.copy()
        
        # Separate target
        y = None
        if target_col:
            y = df[target_col]
            df = df.drop(columns=[target_col])
        
        # Handle categorical columns
        cat_cols = df.select_dtypes(include=['object']).columns
        for col in cat_cols:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                df[col] = self.label_encoders[col].fit_transform(df[col].astype(str))
            else:
                df[col] = self.label_encoders[col].transform(df[col].astype(str))
        
        # Handle missing values
        df = df.fillna(df.mean())
        
        return df, y
    
    def get_models(self, problem_type: str) -> Dict[str, Any]:
        """Get list of models based on problem type."""
        if problem_type == 'classification':
            return {
                'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),
                'XGBoost': XGBClassifier(n_estimators=100, random_state=42, use_label_encoder=False, eval_metric='logloss'),
                'LightGBM': LGBMClassifier(n_estimators=100, random_state=42, verbose=-1),
                'Logistic Regression': LogisticRegression(random_state=42, max_iter=1000),
                'SVM': SVC(random_state=42, probability=True),
                'Decision Tree': DecisionTreeClassifier(random_state=42),
                'KNN': KNeighborsClassifier(n_neighbors=5),
                'Naive Bayes': GaussianNB()
            }
        elif problem_type == 'regression':
            return {
                'Random Forest': RandomForestRegressor(n_estimators=100, random_state=42),
                'XGBoost': XGBRegressor(n_estimators=100, random_state=42),
                'LightGBM': LGBMRegressor(n_estimators=100, random_state=42, verbose=-1),
                'Linear Regression': LinearRegression(),
                'Ridge': Ridge(random_state=42),
                'Lasso': Lasso(random_state=42),
                'SVR': SVR(),
                'Decision Tree': DecisionTreeRegressor(random_state=42),
                'KNN': KNeighborsRegressor(n_neighbors=5)
            }
        else:  # clustering
            return {
                'K-Means': KMeans(n_clusters=3, random_state=42),
                'DBSCAN': DBSCAN(eps=0.5, min_samples=5),
                'Agglomerative': AgglomerativeClustering(n_clusters=3)
            }
    
    def train_and_evaluate(self, df: pd.DataFrame, target_col: str, 
                          test_size: float = 0.2, cv_folds: int = 5) -> List[ModelResult]:
        """
        Train and evaluate all applicable models.
        
        Returns:
            List of ModelResult sorted by performance
        """
        import time
        
        # Detect problem type
        problem_type = self.detect_problem_type(df, target_col)
        
        # Preprocess
        X, y = self.preprocess_data(df, target_col)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y if problem_type == 'classification' else None
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Get models
        models = self.get_models(problem_type)
        
        results = []
        
        for name, model in models.items():
            try:
                start_time = time.time()
                
                # Train model
                model.fit(X_train_scaled, y_train)
                
                # Cross-validation
                if problem_type != 'clustering':
                    cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=cv_folds)
                    cv_score = cv_scores.mean()
                else:
                    cv_score = 0  # Clustering doesn't use CV
                
                # Predictions
                y_pred = model.predict(X_test_scaled)
                
                # Calculate metrics
                training_time = time.time() - start_time
                metrics = self._calculate_metrics(y_test, y_pred, problem_type)
                
                # Feature importance
                feature_importance = None
                if hasattr(model, 'feature_importances_'):
                    feature_importance = dict(zip(X.columns, model.feature_importances_))
                elif hasattr(model, 'coef_'):
                    feature_importance = dict(zip(X.columns, np.abs(model.coef_).flatten()))
                
                result = ModelResult(
                    model_name=name,
                    model_type=problem_type,
                    score=cv_score if problem_type != 'clustering' else metrics.get('silhouette', 0),
                    params=model.get_params(),
                    training_time=training_time,
                    predictions=y_pred,
                    feature_importance=feature_importance,
                    metrics=metrics
                )
                
                results.append(result)
                
            except Exception as e:
                print(f"Error training {name}: {e}")
                continue
        
        # Sort by score
        if problem_type == 'regression':
            results.sort(key=lambda x: x.metrics.get('rmse', float('inf')))
        else:
            results.sort(key=lambda x: x.score, reverse=True)
        
        self.results = results
        self.best_model = results[0] if results else None
        
        return results
    
    def _calculate_metrics(self, y_true, y_pred, problem_type: str) -> Dict[str, float]:
        """Calculate appropriate metrics based on problem type."""
        metrics = {}
        
        if problem_type == 'classification':
            metrics['accuracy'] = accuracy_score(y_true, y_pred)
            
            # Handle multi-class vs binary
            average = 'weighted' if len(np.unique(y_true)) > 2 else 'binary'
            metrics['precision'] = precision_score(y_true, y_pred, average=average, zero_division=0)
            metrics['recall'] = recall_score(y_true, y_pred, average=average, zero_division=0)
            metrics['f1'] = f1_score(y_true, y_pred, average=average, zero_division=0)
            
        elif problem_type == 'regression':
            metrics['mse'] = mean_squared_error(y_true, y_pred)
            metrics['rmse'] = np.sqrt(metrics['mse'])
            metrics['mae'] = mean_absolute_error(y_true, y_pred)
            metrics['r2'] = r2_score(y_true, y_pred)
            
        else:  # clustering
            from sklearn.metrics import silhouette_score
            try:
                metrics['silhouette'] = silhouette_score(y_true.reshape(-1, 1), y_pred)
            except:
                metrics['silhouette'] = 0
        
        return metrics
    
    def get_recommendations(self) -> Dict[str, Any]:
        """Get recommendations based on model comparison."""
        if not self.results:
            return {"error": "No models trained yet"}
        
        best = self.best_model
        
        recommendations = {
            "best_model": {
                "name": best.model_name,
                "type": best.model_type,
                "score": best.score,
                "training_time_seconds": round(best.training_time, 2)
            },
            "top_3_models": [
                {
                    "name": r.model_name,
                    "score": r.score,
                    "metrics": r.metrics
                }
                for r in self.results[:3]
            ],
            "key_insights": [],
            "recommendations": []
        }
        
        # Generate insights
        if best.model_type == 'classification':
            if best.metrics.get('accuracy', 0) > 0.9:
                recommendations["key_insights"].append("Dataset has strong predictive signals")
            elif best.metrics.get('accuracy', 0) < 0.6:
                recommendations["key_insights"].append("Dataset may need more features or data")
        
        elif best.model_type == 'regression':
            r2 = best.metrics.get('r2', 0)
            if r2 > 0.8:
                recommendations["key_insights"].append("Strong linear relationship detected")
            elif r2 < 0.3:
                recommendations["key_insights"].append("Weak predictive power - consider feature engineering")
        
        # Feature importance insights
        if best.feature_importance:
            top_feature = max(best.feature_importance.items(), key=lambda x: x[1])
            recommendations["key_insights"].append(f"Most important feature: {top_feature[0]} ({top_feature[1]:.1%})")
        
        # Add recommendations
        if any(r.model_name == 'XGBoost' or r.model_name == 'LightGBM' for r in self.results[:3]):
            recommendations["recommendations"].append("Gradient boosting models perform well - use for production")
        
        if best.training_time > 10:
            recommendations["recommendations"].append("Consider model optimization for faster predictions")
        
        return recommendations
    
    def export_best_model(self, filepath: str):
        """Export the best model to file."""
        import pickle
        
        if not self.best_model:
            raise ValueError("No model trained yet")
        
        # Re-train best model on full dataset
        model_info = {
            'model_name': self.best_model.model_name,
            'model_type': self.best_model.model_type,
            'params': self.best_model.params,
            'metrics': self.best_model.metrics,
            'feature_importance': self.best_model.feature_importance,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_info, f)
        
        return filepath


class AnomalyDetector:
    """Detects anomalies in datasets using multiple methods."""
    
    def __init__(self):
        self.methods = {}
        self.results = {}
    
    def detect(self, df: pd.DataFrame, method: str = 'isolation_forest', 
               contamination: float = 0.1) -> pd.DataFrame:
        """
        Detect anomalies using specified method.
        
        Args:
            df: Input dataframe
            method: 'isolation_forest', 'dbscan', 'zscore', 'iqr'
            contamination: Expected proportion of outliers
            
        Returns:
            DataFrame with anomaly labels and scores
        """
        from sklearn.ensemble import IsolationForest
        from sklearn.neighbors import LocalOutlierFactor
        
        df_numeric = df.select_dtypes(include=[np.number])
        
        if method == 'isolation_forest':
            model = IsolationForest(contamination=contamination, random_state=42)
            labels = model.fit_predict(df_numeric)
            scores = model.decision_function(df_numeric)
            
        elif method == 'lof':
            model = LocalOutlierFactor(contamination=contamination)
            labels = model.fit_predict(df_numeric)
            scores = model.negative_outlier_factor_
            
        elif method == 'zscore':
            z_scores = np.abs((df_numeric - df_numeric.mean()) / df_numeric.std())
            labels = np.where(z_scores.max(axis=1) > 3, -1, 1)
            scores = -z_scores.max(axis=1)
            
        elif method == 'iqr':
            Q1 = df_numeric.quantile(0.25)
            Q3 = df_numeric.quantile(0.75)
            IQR = Q3 - Q1
            outliers = ((df_numeric < (Q1 - 1.5 * IQR)) | (df_numeric > (Q3 + 1.5 * IQR))).any(axis=1)
            labels = np.where(outliers, -1, 1)
            scores = np.zeros(len(df))
        
        else:
            raise ValueError(f"Unknown method: {method}")
        
        result_df = df.copy()
        result_df['anomaly'] = labels
        result_df['anomaly_score'] = scores
        result_df['is_anomaly'] = labels == -1
        
        self.results[method] = result_df
        
        return result_df
    
    def compare_methods(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Compare multiple anomaly detection methods."""
        methods = ['isolation_forest', 'lof', 'zscore', 'iqr']
        comparison = {}
        
        for method in methods:
            result = self.detect(df, method=method)
            anomaly_count = result['is_anomaly'].sum()
            anomaly_pct = anomaly_count / len(result) * 100
            
            comparison[method] = {
                'anomaly_count': int(anomaly_count),
                'anomaly_percentage': round(anomaly_pct, 2),
                'sample_anomalies': result[result['is_anomaly']].head(5).to_dict('records')
            }
        
        return comparison
    
    def get_anomaly_summary(self, df: pd.DataFrame, method: str = 'isolation_forest') -> Dict[str, Any]:
        """Get summary of detected anomalies."""
        result = self.detect(df, method=method)
        anomalies = result[result['is_anomaly']]
        
        if len(anomalies) == 0:
            return {
                'total_anomalies': 0,
                'message': 'No anomalies detected',
                'recommendation': 'Data appears consistent'
            }
        
        summary = {
            'total_anomalies': len(anomalies),
            'anomaly_percentage': round(len(anomalies) / len(result) * 100, 2),
            'affected_columns': [],
            'severity': 'low'
        }
        
        # Determine severity
        if summary['anomaly_percentage'] > 10:
            summary['severity'] = 'high'
        elif summary['anomaly_percentage'] > 5:
            summary['severity'] = 'medium'
        
        # Find affected columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if anomalies[col].std() > df[col].std() * 2:
                summary['affected_columns'].append(col)
        
        # Recommendations
        if summary['severity'] == 'high':
            summary['recommendation'] = 'Review data collection process - high anomaly rate detected'
        elif summary['severity'] == 'medium':
            summary['recommendation'] = 'Investigate anomalies - may indicate data quality issues'
        else:
            summary['recommendation'] = 'Minor anomalies detected - within acceptable range'
        
        return summary


# Global instances
automl = AutoML()
anomaly_detector = AnomalyDetector()

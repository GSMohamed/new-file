"""
Continuous Data Quality Monitoring Module
Background quality checks, data drift detection, and schema change alerts
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time
import schedule


class QualityCheckType(Enum):
    """Types of quality checks."""
    COMPLETENESS = "completeness"
    UNIQUENESS = "uniqueness"
    VALIDITY = "validity"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    DRIFT = "drift"
    SCHEMA = "schema"
    DISTRIBUTION = "distribution"


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class QualityMetric:
    """Data quality metric measurement."""
    dataset_id: str
    check_type: QualityCheckType
    metric_name: str
    value: float
    threshold: float
    passed: bool
    timestamp: datetime
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DataDriftDetection:
    """Data drift detection result."""
    dataset_id: str
    feature_name: str
    drift_type: str  # 'data_drift', 'concept_drift', 'prediction_drift'
    drift_score: float
    p_value: float
    is_drift_detected: bool
    reference_stats: Dict[str, Any]
    current_stats: Dict[str, Any]
    timestamp: datetime


@dataclass
class SchemaChange:
    """Schema change detection."""
    dataset_id: str
    change_type: str  # 'column_added', 'column_removed', 'type_changed', 'nullability_changed'
    column_name: str
    old_value: Optional[Any]
    new_value: Optional[Any]
    timestamp: datetime
    breaking_change: bool = False


@dataclass
class QualityAlert:
    """Quality monitoring alert."""
    alert_id: str
    dataset_id: str
    severity: AlertSeverity
    title: str
    message: str
    check_type: QualityCheckType
    timestamp: datetime
    acknowledged: bool = False
    resolved: bool = False


class QualityMonitor:
    """Monitor data quality continuously."""
    
    def __init__(self):
        self.metrics_history: Dict[str, List[QualityMetric]] = {}
        self.drift_detections: List[DataDriftDetection] = []
        self.schema_changes: List[SchemaChange] = []
        self.alerts: List[QualityAlert] = []
        self.monitored_datasets: Dict[str, Dict] = {}
        self.baseline_stats: Dict[str, Dict] = {}
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def register_dataset(self, dataset_id: str,
                        data_source: callable,
                        checks: List[QualityCheckType] = None,
                        check_interval_minutes: int = 60,
                        custom_thresholds: Dict[str, float] = None):
        """
        Register dataset for monitoring.
        
        Args:
            dataset_id: Dataset identifier
            data_source: Function that returns DataFrame
            checks: List of check types to perform
            check_interval_minutes: How often to check
            custom_thresholds: Custom thresholds for checks
        """
        self.monitored_datasets[dataset_id] = {
            'dataset_id': dataset_id,
            'data_source': data_source,
            'checks': checks or list(QualityCheckType),
            'interval': check_interval_minutes,
            'thresholds': custom_thresholds or self._get_default_thresholds(),
            'last_check': None,
            'status': 'active'
        }
        
        # Capture baseline
        df = data_source()
        self.baseline_stats[dataset_id] = self._compute_baseline(df)
    
    def _get_default_thresholds(self) -> Dict[str, float]:
        """Get default quality thresholds."""
        return {
            'completeness_min': 0.95,  # 95% non-null
            'uniqueness_min': 0.90,    # 90% unique for keys
            'validity_min': 0.98,      # 98% valid values
            'drift_threshold': 0.05,   # p-value threshold
            'schema_change_sensitivity': 'high'
        }
    
    def _compute_baseline(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Compute baseline statistics for drift detection."""
        baseline = {
            'row_count': len(df),
            'column_stats': {}
        }
        
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                baseline['column_stats'][col] = {
                    'type': 'numeric',
                    'mean': float(df[col].mean()),
                    'std': float(df[col].std()),
                    'min': float(df[col].min()),
                    'max': float(df[col].max()),
                    'quantiles': df[col].quantile([0.25, 0.5, 0.75]).to_dict()
                }
            else:
                baseline['column_stats'][col] = {
                    'type': 'categorical',
                    'unique_count': df[col].nunique(),
                    'top_values': df[col].value_counts().head(5).to_dict()
                }
        
        return baseline
    
    def start_monitoring(self):
        """Start continuous monitoring."""
        def monitor_loop():
            while not self._stop_event.is_set():
                self.run_all_checks()
                time.sleep(60)  # Check every minute
        
        self._monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self._monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop monitoring."""
        self._stop_event.set()
    
    def run_all_checks(self) -> Dict[str, List[QualityMetric]]:
        """Run quality checks on all monitored datasets."""
        all_results = {}
        
        for dataset_id, config in self.monitored_datasets.items():
            if config['status'] != 'active':
                continue
            
            # Check if it's time to run
            last_check = config['last_check']
            if last_check:
                minutes_since = (datetime.now() - last_check).total_seconds() / 60
                if minutes_since < config['interval']:
                    continue
            
            try:
                # Get current data
                df = config['data_source']()
                
                # Run checks
                results = []
                for check_type in config['checks']:
                    metrics = self._run_check(dataset_id, df, check_type, config['thresholds'])
                    results.extend(metrics)
                
                # Detect drift
                drift_results = self._detect_drift(dataset_id, df)
                
                # Check schema changes
                schema_changes = self._detect_schema_changes(dataset_id, df)
                
                # Store results
                if dataset_id not in self.metrics_history:
                    self.metrics_history[dataset_id] = []
                self.metrics_history[dataset_id].extend(results)
                
                all_results[dataset_id] = results
                
                # Update last check
                config['last_check'] = datetime.now()
                
            except Exception as e:
                print(f"Error monitoring {dataset_id}: {e}")
        
        return all_results
    
    def _run_check(self, dataset_id: str, df: pd.DataFrame,
                  check_type: QualityCheckType,
                  thresholds: Dict[str, float]) -> List[QualityMetric]:
        """Run a specific quality check."""
        metrics = []
        
        if check_type == QualityCheckType.COMPLETENESS:
            for col in df.columns:
                null_rate = df[col].isnull().sum() / len(df)
                completeness = 1 - null_rate
                
                metrics.append(QualityMetric(
                    dataset_id=dataset_id,
                    check_type=check_type,
                    metric_name=f'{col}_completeness',
                    value=completeness,
                    threshold=thresholds['completeness_min'],
                    passed=completeness >= thresholds['completeness_min'],
                    timestamp=datetime.now(),
                    details={'null_count': int(df[col].isnull().sum())}
                ))
        
        elif check_type == QualityCheckType.UNIQUENESS:
            for col in df.select_dtypes(include=['object']).columns:
                if df[col].nunique() / len(df) > 0.5:  # High cardinality
                    duplicate_rate = df[col].duplicated().sum() / len(df)
                    uniqueness = 1 - duplicate_rate
                    
                    metrics.append(QualityMetric(
                        dataset_id=dataset_id,
                        check_type=check_type,
                        metric_name=f'{col}_uniqueness',
                        value=uniqueness,
                        threshold=thresholds['uniqueness_min'],
                        passed=uniqueness >= thresholds['uniqueness_min'],
                        timestamp=datetime.now()
                    ))
        
        elif check_type == QualityCheckType.DISTRIBUTION:
            for col in df.select_dtypes(include=[np.number]).columns:
                # Check for outliers using IQR
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                outlier_count = ((df[col] < (Q1 - 1.5 * IQR)) | 
                                (df[col] > (Q3 + 1.5 * IQR))).sum()
                outlier_rate = outlier_count / len(df)
                
                metrics.append(QualityMetric(
                    dataset_id=dataset_id,
                    check_type=check_type,
                    metric_name=f'{col}_outlier_rate',
                    value=outlier_rate,
                    threshold=0.05,
                    passed=outlier_rate <= 0.05,
                    timestamp=datetime.now(),
                    details={'outlier_count': int(outlier_count)}
                ))
        
        return metrics
    
    def _detect_drift(self, dataset_id: str,
                     current_df: pd.DataFrame) -> List[DataDriftDetection]:
        """Detect data drift from baseline."""
        baseline = self.baseline_stats.get(dataset_id)
        if not baseline:
            return []
        
        drift_results = []
        
        for col in current_df.columns:
            if col not in baseline['column_stats']:
                continue
            
            baseline_stats = baseline['column_stats'][col]
            
            if baseline_stats['type'] == 'numeric' and current_df[col].dtype in ['int64', 'float64']:
                # KS test for drift
                try:
                    from scipy import stats
                    
                    # Generate baseline sample
                    baseline_mean = baseline_stats['mean']
                    baseline_std = baseline_stats['std']
                    baseline_sample = np.random.normal(baseline_mean, baseline_std, 1000)
                    
                    current_sample = current_df[col].dropna().values
                    
                    if len(current_sample) > 0:
                        statistic, p_value = stats.ks_2samp(baseline_sample, current_sample)
                        
                        is_drift = p_value < 0.05
                        
                        if is_drift:
                            drift = DataDriftDetection(
                                dataset_id=dataset_id,
                                feature_name=col,
                                drift_type='data_drift',
                                drift_score=float(statistic),
                                p_value=float(p_value),
                                is_drift_detected=True,
                                reference_stats=baseline_stats,
                                current_stats={
                                    'mean': float(current_df[col].mean()),
                                    'std': float(current_df[col].std())
                                },
                                timestamp=datetime.now()
                            )
                            
                            drift_results.append(drift)
                            self.drift_detections.append(drift)
                            
                            # Create alert
                            self._create_alert(
                                dataset_id=dataset_id,
                                severity=AlertSeverity.WARNING,
                                title=f"Data drift detected in {col}",
                                message=f"Feature {col} shows significant drift from baseline (p={p_value:.4f})",
                                check_type=QualityCheckType.DRIFT
                            )
                
                except Exception as e:
                    print(f"Drift detection error for {col}: {e}")
        
        return drift_results
    
    def _detect_schema_changes(self, dataset_id: str,
                              current_df: pd.DataFrame) -> List[SchemaChange]:
        """Detect schema changes."""
        baseline = self.baseline_stats.get(dataset_id)
        if not baseline:
            return []
        
        changes = []
        baseline_cols = set(baseline['column_stats'].keys())
        current_cols = set(current_df.columns)
        
        # Added columns
        for col in current_cols - baseline_cols:
            change = SchemaChange(
                dataset_id=dataset_id,
                change_type='column_added',
                column_name=col,
                old_value=None,
                new_value=str(current_df[col].dtype),
                timestamp=datetime.now(),
                breaking_change=False
            )
            changes.append(change)
            self.schema_changes.append(change)
        
        # Removed columns
        for col in baseline_cols - current_cols:
            change = SchemaChange(
                dataset_id=dataset_id,
                change_type='column_removed',
                column_name=col,
                old_value=None,
                new_value=None,
                timestamp=datetime.now(),
                breaking_change=True
            )
            changes.append(change)
            self.schema_changes.append(change)
            
            self._create_alert(
                dataset_id=dataset_id,
                severity=AlertSeverity.ERROR,
                title=f"Column removed: {col}",
                message=f"Breaking change: Column {col} was removed from dataset",
                check_type=QualityCheckType.SCHEMA
            )
        
        return changes
    
    def _create_alert(self, dataset_id: str, severity: AlertSeverity,
                     title: str, message: str, check_type: QualityCheckType):
        """Create quality alert."""
        alert = QualityAlert(
            alert_id=f"alert_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            dataset_id=dataset_id,
            severity=severity,
            title=title,
            message=message,
            check_type=check_type,
            timestamp=datetime.now()
        )
        
        self.alerts.append(alert)
    
    def get_quality_score(self, dataset_id: str,
                         hours: int = 24) -> Dict[str, Any]:
        """Calculate overall quality score."""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        metrics = self.metrics_history.get(dataset_id, [])
        recent_metrics = [m for m in metrics if m.timestamp > cutoff]
        
        if not recent_metrics:
            return {'score': 0, 'status': 'unknown'}
        
        passed_checks = sum(1 for m in recent_metrics if m.passed)
        total_checks = len(recent_metrics)
        
        score = (passed_checks / total_checks) * 100 if total_checks > 0 else 0
        
        status = 'excellent' if score >= 95 else 'good' if score >= 85 else 'fair' if score >= 70 else 'poor'
        
        return {
            'score': round(score, 2),
            'status': status,
            'passed_checks': passed_checks,
            'failed_checks': total_checks - passed_checks,
            'by_type': self._score_by_type(recent_metrics)
        }
    
    def _score_by_type(self, metrics: List[QualityMetric]) -> Dict[str, float]:
        """Calculate scores by check type."""
        by_type = {}
        
        for check_type in QualityCheckType:
            type_metrics = [m for m in metrics if m.check_type == check_type]
            if type_metrics:
                passed = sum(1 for m in type_metrics if m.passed)
                by_type[check_type.value] = round((passed / len(type_metrics)) * 100, 2)
        
        return by_type
    
    def get_alerts(self, severity: AlertSeverity = None,
                  acknowledged: bool = False) -> List[QualityAlert]:
        """Get quality alerts."""
        alerts = [a for a in self.alerts if a.acknowledged == acknowledged]
        
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        return sorted(alerts, key=lambda x: x.timestamp, reverse=True)


class QualitySLA:
    """Define and monitor data quality SLAs."""
    
    def __init__(self, monitor: QualityMonitor):
        self.monitor = monitor
        self.slas: Dict[str, Dict] = {}
    
    def define_sla(self, dataset_id: str,
                  min_quality_score: float = 90.0,
                  max_drift_features: int = 2,
                  response_time_hours: int = 24):
        """Define quality SLA for dataset."""
        self.slas[dataset_id] = {
            'dataset_id': dataset_id,
            'min_quality_score': min_quality_score,
            'max_drift_features': max_drift_features,
            'response_time_hours': response_time_hours,
            'created_at': datetime.now()
        }
    
    def check_sla_compliance(self, dataset_id: str) -> Dict[str, Any]:
        """Check if dataset meets SLA."""
        sla = self.slas.get(dataset_id)
        if not sla:
            return {'error': 'No SLA defined'}
        
        quality_score = self.monitor.get_quality_score(dataset_id)
        recent_drifts = [
            d for d in self.monitor.drift_detections
            if d.dataset_id == dataset_id and 
            d.timestamp > datetime.now() - timedelta(hours=24)
        ]
        
        compliant = (
            quality_score.get('score', 0) >= sla['min_quality_score'] and
            len(recent_drifts) <= sla['max_drift_features']
        )
        
        return {
            'dataset_id': dataset_id,
            'compliant': compliant,
            'quality_score': quality_score.get('score'),
            'drift_count': len(recent_drifts),
            'sla': sla
        }


# Global instances
quality_monitor = QualityMonitor()
quality_sla = QualitySLA(quality_monitor)


# Convenience functions
def start_monitoring_dataset(dataset_id: str,
                             data_source: callable,
                             interval_minutes: int = 60):
    """Quick function to start monitoring."""
    quality_monitor.register_dataset(
        dataset_id, data_source,
        check_interval_minutes=interval_minutes
    )
    quality_monitor.start_monitoring()


def get_quality_report(dataset_id: str) -> Dict[str, Any]:
    """Quick function to get quality report."""
    return {
        'score': quality_monitor.get_quality_score(dataset_id),
        'alerts': len(quality_monitor.get_alerts()),
        'drifts': len([d for d in quality_monitor.drift_detections 
                      if d.dataset_id == dataset_id])
    }

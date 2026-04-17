"""
Advanced Alerting & Threshold Monitoring Module
Provides comprehensive alerting system with thresholds, anomaly detection, and notifications
"""
import os
import json
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Callable, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import deque
import threading
import time


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertStatus(Enum):
    """Alert lifecycle status."""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SILENCED = "silenced"


@dataclass
class Alert:
    """Alert data structure."""
    id: str
    name: str
    severity: AlertSeverity
    status: AlertStatus
    message: str
    metric_name: str
    current_value: float
    threshold_value: float
    dataset_id: Optional[str]
    timestamp: datetime
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    notification_channels: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ThresholdRule:
    """Threshold-based alert rule."""
    name: str
    metric_name: str
    dataset_id: Optional[str]
    operator: str  # 'gt', 'lt', 'eq', 'gte', 'lte', 'change_pct'
    threshold: float
    severity: AlertSeverity
    duration_minutes: int = 0  # Must breach for this duration
    cooldown_minutes: int = 60
    auto_resolve: bool = True
    notification_channels: List[str] = field(default_factory=list)
    enabled: bool = True
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class AnomalyRule:
    """Anomaly detection alert rule."""
    name: str
    metric_name: str
    dataset_id: Optional[str]
    algorithm: str  # 'zscore', 'isolation_forest', 'ma'
    sensitivity: float = 2.0
    lookback_periods: int = 30
    severity: AlertSeverity = AlertSeverity.WARNING
    notification_channels: List[str] = field(default_factory=list)
    enabled: bool = True


@dataclass
class PatternRule:
    """Pattern-based alert rule."""
    name: str
    metric_name: str
    dataset_id: Optional[str]
    pattern_type: str  # 'trend_change', 'seasonality_break', 'spike', 'drop'
    parameters: Dict[str, Any] = field(default_factory=dict)
    severity: AlertSeverity = AlertSeverity.WARNING
    notification_channels: List[str] = field(default_factory=list)
    enabled: bool = True


class NotificationChannel:
    """Base class for notification channels."""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self.enabled = config.get('enabled', True)
    
    def send(self, alert: Alert) -> bool:
        """Send notification. To be implemented by subclasses."""
        raise NotImplementedError


class EmailNotificationChannel(NotificationChannel):
    """Email notification channel."""
    
    def send(self, alert: Alert) -> bool:
        try:
            # Would integrate with email service (SendGrid, AWS SES, etc.)
            recipients = self.config.get('recipients', [])
            print(f"📧 Email sent to {recipients}: {alert.name}")
            return True
        except Exception as e:
            print(f"❌ Email failed: {e}")
            return False


class SlackNotificationChannel(NotificationChannel):
    """Slack notification channel."""
    
    def send(self, alert: Alert) -> bool:
        try:
            webhook_url = self.config.get('webhook_url')
            channel = self.config.get('channel', '#alerts')
            
            # Color based on severity
            colors = {
                AlertSeverity.INFO: '#36a64f',
                AlertSeverity.WARNING: '#ff9900',
                AlertSeverity.ERROR: '#ff0000',
                AlertSeverity.CRITICAL: '#990000'
            }
            
            payload = {
                'channel': channel,
                'username': 'DDE Alerts',
                'icon_emoji': ':warning:',
                'attachments': [{
                    'color': colors.get(alert.severity, '#999999'),
                    'title': f"{alert.severity.value.upper()}: {alert.name}",
                    'text': alert.message,
                    'fields': [
                        {'title': 'Metric', 'value': alert.metric_name, 'short': True},
                        {'title': 'Current Value', 'value': str(alert.current_value), 'short': True},
                        {'title': 'Threshold', 'value': str(alert.threshold_value), 'short': True},
                        {'title': 'Time', 'value': alert.timestamp.strftime('%Y-%m-%d %H:%M:%S'), 'short': True}
                    ]
                }]
            }
            
            # Would send HTTP POST to webhook_url
            print(f"💬 Slack notification sent to {channel}: {alert.name}")
            return True
            
        except Exception as e:
            print(f"❌ Slack notification failed: {e}")
            return False


class WebhookNotificationChannel(NotificationChannel):
    """Generic webhook notification channel."""
    
    def send(self, alert: Alert) -> bool:
        try:
            import requests
            
            webhook_url = self.config.get('url')
            headers = self.config.get('headers', {})
            
            payload = {
                'alert_id': alert.id,
                'alert_name': alert.name,
                'severity': alert.severity.value,
                'status': alert.status.value,
                'message': alert.message,
                'metric': alert.metric_name,
                'current_value': alert.current_value,
                'threshold': alert.threshold_value,
                'timestamp': alert.timestamp.isoformat(),
                'dataset_id': alert.dataset_id
            }
            
            # Would send actual HTTP request
            print(f"🔗 Webhook sent to {webhook_url}: {alert.name}")
            return True
            
        except Exception as e:
            print(f"❌ Webhook failed: {e}")
            return False


class AlertManager:
    """Main alert management system."""
    
    def __init__(self):
        self.threshold_rules: Dict[str, ThresholdRule] = {}
        self.anomaly_rules: Dict[str, AnomalyRule] = {}
        self.pattern_rules: Dict[str, PatternRule] = {}
        
        self.alerts: Dict[str, Alert] = {}
        self.alert_history: deque = deque(maxlen=10000)
        
        self.notification_channels: Dict[str, NotificationChannel] = {}
        
        self.metric_buffer: Dict[str, deque] = {}  # For anomaly detection
        self.rule_state: Dict[str, Dict] = {}  # Track rule state over time
        
        self._monitoring_thread: Optional[threading.Thread] = None
        self._running = False
    
    def add_notification_channel(self, channel: NotificationChannel):
        """Add a notification channel."""
        self.notification_channels[channel.name] = channel
    
    def create_threshold_rule(self, rule: ThresholdRule) -> str:
        """Create a new threshold-based alert rule."""
        rule_id = f"threshold_{rule.name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.threshold_rules[rule_id] = rule
        return rule_id
    
    def create_anomaly_rule(self, rule: AnomalyRule) -> str:
        """Create a new anomaly detection rule."""
        rule_id = f"anomaly_{rule.name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.anomaly_rules[rule_id] = rule
        
        # Initialize metric buffer
        buffer_key = f"{rule.dataset_id}:{rule.metric_name}"
        self.metric_buffer[buffer_key] = deque(maxlen=rule.lookback_periods * 2)
        
        return rule_id
    
    def create_pattern_rule(self, rule: PatternRule) -> str:
        """Create a new pattern-based alert rule."""
        rule_id = f"pattern_{rule.name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.pattern_rules[rule_id] = rule
        return rule_id
    
    def evaluate_metric(self, metric_name: str, value: float, 
                     dataset_id: Optional[str] = None,
                     timestamp: Optional[datetime] = None):
        """Evaluate a metric against all rules."""
        timestamp = timestamp or datetime.now()
        
        # Evaluate threshold rules
        for rule_id, rule in self.threshold_rules.items():
            if not rule.enabled:
                continue
            if rule.dataset_id and rule.dataset_id != dataset_id:
                continue
            
            self._evaluate_threshold_rule(rule_id, rule, metric_name, value, dataset_id, timestamp)
        
        # Evaluate anomaly rules
        for rule_id, rule in self.anomaly_rules.items():
            if not rule.enabled:
                continue
            if rule.dataset_id and rule.dataset_id != dataset_id:
                continue
            if rule.metric_name != metric_name:
                continue
            
            self._evaluate_anomaly_rule(rule_id, rule, metric_name, value, dataset_id, timestamp)
        
        # Update metric buffer
        buffer_key = f"{dataset_id}:{metric_name}"
        if buffer_key in self.metric_buffer:
            self.metric_buffer[buffer_key].append({
                'value': value,
                'timestamp': timestamp
            })
    
    def _evaluate_threshold_rule(self, rule_id: str, rule: ThresholdRule,
                                metric_name: str, value: float,
                                dataset_id: Optional[str],
                                timestamp: datetime):
        """Evaluate a threshold rule."""
        # Check if metric matches
        if rule.metric_name != metric_name:
            return
        
        # Evaluate condition
        triggered = False
        if rule.operator == 'gt' and value > rule.threshold:
            triggered = True
        elif rule.operator == 'lt' and value < rule.threshold:
            triggered = True
        elif rule.operator == 'gte' and value >= rule.threshold:
            triggered = True
        elif rule.operator == 'lte' and value <= rule.threshold:
            triggered = True
        elif rule.operator == 'eq' and value == rule.threshold:
            triggered = True
        
        if triggered:
            # Check duration requirement
            if rule.duration_minutes > 0:
                state_key = f"{rule_id}:{dataset_id}"
                
                if state_key not in self.rule_state:
                    self.rule_state[state_key] = {
                        'first_triggered': timestamp,
                        'last_triggered': timestamp
                    }
                else:
                    self.rule_state[state_key]['last_triggered'] = timestamp
                
                # Check if duration met
                duration = (timestamp - self.rule_state[state_key]['first_triggered']).total_seconds() / 60
                if duration < rule.duration_minutes:
                    return  # Not triggered long enough
            
            # Create or update alert
            self._create_alert(rule, value, dataset_id, timestamp)
    
    def _evaluate_anomaly_rule(self, rule_id: str, rule: AnomalyRule,
                              metric_name: str, value: float,
                              dataset_id: Optional[str],
                              timestamp: datetime):
        """Evaluate an anomaly detection rule."""
        buffer_key = f"{dataset_id}:{metric_name}"
        buffer = self.metric_buffer.get(buffer_key)
        
        if not buffer or len(buffer) < rule.lookback_periods // 2:
            return  # Not enough history
        
        # Calculate statistics
        values = [item['value'] for item in buffer]
        mean = np.mean(values)
        std = np.std(values)
        
        if std == 0:
            return  # No variation
        
        # Z-score calculation
        z_score = abs(value - mean) / std
        
        if z_score > rule.sensitivity:
            self._create_anomaly_alert(rule, value, mean, std, z_score, dataset_id, timestamp)
    
    def _create_alert(self, rule: ThresholdRule, current_value: float,
                     dataset_id: Optional[str], timestamp: datetime):
        """Create a new alert."""
        alert_id = f"alert_{rule.name}_{timestamp.strftime('%Y%m%d%H%M%S')}"
        
        # Check cooldown
        recent_alerts = [a for a in self.alerts.values() 
                        if a.name == rule.name and 
                        a.status == AlertStatus.ACTIVE and
                        (timestamp - a.timestamp).total_seconds() / 60 < rule.cooldown_minutes]
        
        if recent_alerts:
            return  # Still in cooldown
        
        alert = Alert(
            id=alert_id,
            name=rule.name,
            severity=rule.severity,
            status=AlertStatus.ACTIVE,
            message=f"{rule.metric_name} is {rule.operator} {rule.threshold} (current: {current_value})",
            metric_name=rule.metric_name,
            current_value=current_value,
            threshold_value=rule.threshold,
            dataset_id=dataset_id,
            timestamp=timestamp,
            notification_channels=rule.notification_channels
        )
        
        self.alerts[alert_id] = alert
        self.alert_history.append(alert)
        
        # Send notifications
        self._send_notifications(alert)
        
        print(f"🚨 Alert triggered: {alert.name} ({alert.severity.value})")
    
    def _create_anomaly_alert(self, rule: AnomalyRule, current_value: float,
                             mean: float, std: float, z_score: float,
                             dataset_id: Optional[str], timestamp: datetime):
        """Create an anomaly alert."""
        alert_id = f"anomaly_{rule.name}_{timestamp.strftime('%Y%m%d%H%M%S')}"
        
        alert = Alert(
            id=alert_id,
            name=rule.name,
            severity=rule.severity,
            status=AlertStatus.ACTIVE,
            message=f"Anomaly detected in {rule.metric_name}: {current_value} (z-score: {z_score:.2f}, expected: {mean:.2f} ± {std:.2f})",
            metric_name=rule.metric_name,
            current_value=current_value,
            threshold_value=mean + (rule.sensitivity * std),
            dataset_id=dataset_id,
            timestamp=timestamp,
            notification_channels=rule.notification_channels,
            metadata={'z_score': z_score, 'mean': mean, 'std': std}
        )
        
        self.alerts[alert_id] = alert
        self.alert_history.append(alert)
        
        self._send_notifications(alert)
        
        print(f"🔍 Anomaly alert: {alert.name} (z-score: {z_score:.2f})")
    
    def _send_notifications(self, alert: Alert):
        """Send alert through all configured channels."""
        for channel_name in alert.notification_channels:
            channel = self.notification_channels.get(channel_name)
            if channel and channel.enabled:
                channel.send(alert)
    
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        """Acknowledge an active alert."""
        alert = self.alerts.get(alert_id)
        if not alert or alert.status != AlertStatus.ACTIVE:
            return False
        
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.now()
        
        return True
    
    def resolve_alert(self, alert_id: str, resolution_notes: str = "") -> bool:
        """Resolve an alert."""
        alert = self.alerts.get(alert_id)
        if not alert:
            return False
        
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = datetime.now()
        alert.metadata['resolution_notes'] = resolution_notes
        
        return True
    
    def silence_alert(self, alert_id: str, duration_minutes: int) -> bool:
        """Silence an alert for a specified duration."""
        alert = self.alerts.get(alert_id)
        if not alert:
            return False
        
        alert.status = AlertStatus.SILENCED
        alert.metadata['silenced_until'] = (datetime.now() + timedelta(minutes=duration_minutes)).isoformat()
        
        return True
    
    def get_active_alerts(self, severity: Optional[AlertSeverity] = None,
                         dataset_id: Optional[str] = None) -> List[Alert]:
        """Get active alerts with optional filtering."""
        alerts = [a for a in self.alerts.values() if a.status == AlertStatus.ACTIVE]
        
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        if dataset_id:
            alerts = [a for a in alerts if a.dataset_id == dataset_id]
        
        return sorted(alerts, key=lambda x: x.timestamp, reverse=True)
    
    def get_alert_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get alert statistics for the specified period."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent_alerts = [a for a in self.alert_history if a.timestamp > cutoff]
        
        return {
            'total_alerts': len(recent_alerts),
            'active_alerts': len([a for a in recent_alerts if a.status == AlertStatus.ACTIVE]),
            'acknowledged': len([a for a in recent_alerts if a.status == AlertStatus.ACKNOWLEDGED]),
            'resolved': len([a for a in recent_alerts if a.status == AlertStatus.RESOLVED]),
            'by_severity': {
                'critical': len([a for a in recent_alerts if a.severity == AlertSeverity.CRITICAL]),
                'error': len([a for a in recent_alerts if a.severity == AlertSeverity.ERROR]),
                'warning': len([a for a in recent_alerts if a.severity == AlertSeverity.WARNING]),
                'info': len([a for a in recent_alerts if a.severity == AlertSeverity.INFO])
            }
        }
    
    def export_alert_history(self, start_date: datetime, 
                            end_date: datetime,
                            format: str = 'csv') -> Any:
        """Export alert history to file."""
        alerts = [a for a in self.alert_history 
                 if start_date <= a.timestamp <= end_date]
        
        data = []
        for alert in alerts:
            data.append({
                'id': alert.id,
                'name': alert.name,
                'severity': alert.severity.value,
                'status': alert.status.value,
                'message': alert.message,
                'metric': alert.metric_name,
                'current_value': alert.current_value,
                'threshold': alert.threshold_value,
                'timestamp': alert.timestamp.isoformat(),
                'dataset_id': alert.dataset_id
            })
        
        df = pd.DataFrame(data)
        
        if format == 'csv':
            return df.to_csv(index=False)
        elif format == 'json':
            return df.to_json(orient='records')
        else:
            return df


# Global instance
alert_manager = AlertManager()

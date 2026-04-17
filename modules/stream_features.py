"""
Real-time Feature Engineering Module
Stream processing for features with freshness guarantees
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time
from collections import deque, defaultdict


class WindowType(Enum):
    """Window types for aggregation."""
    TUMBLING = "tumbling"  # Fixed time windows
    SLIDING = "sliding"    # Overlapping windows
    SESSION = "session"    # Activity-based windows
    GLOBAL = "global"      # All-time


@dataclass
class StreamFeature:
    """Real-time feature definition."""
    feature_name: str
    entity_id: str
    value: Any
    timestamp: datetime
    freshness_ms: float
    source: str
    version: str = "1.0"


@dataclass
class WindowConfig:
    """Window configuration."""
    window_type: WindowType
    window_size_seconds: int
    slide_interval_seconds: Optional[int] = None  # For sliding windows
    session_gap_seconds: Optional[int] = None  # For session windows
    allowed_lateness_seconds: int = 0


class StreamProcessor:
    """Process data streams for feature computation."""
    
    def __init__(self):
        self.event_buffer: deque = deque(maxlen=10000)
        self.feature_computers: Dict[str, Callable] = {}
        self.windows: Dict[str, WindowConfig] = {}
        self.computed_features: Dict[str, List[StreamFeature]] = defaultdict(list)
        self._processing_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def register_feature_computer(self, feature_name: str,
                                  computer_func: Callable):
        """Register function to compute feature from events."""
        self.feature_computers[feature_name] = computer_func
    
    def create_window(self, window_id: str,
                     window_type: WindowType,
                     window_size_seconds: int,
                     slide_interval_seconds: int = None):
        """Create window configuration."""
        self.windows[window_id] = WindowConfig(
            window_type=window_type,
            window_size_seconds=window_size_seconds,
            slide_interval_seconds=slide_interval_seconds
        )
    
    def ingest_event(self, event: Dict[str, Any]):
        """Ingest event into stream."""
        event['ingestion_timestamp'] = datetime.now()
        self.event_buffer.append(event)
        
        # Trigger feature computation
        self._compute_features_for_event(event)
    
    def _compute_features_for_event(self, event: Dict):
        """Compute real-time features for event."""
        entity_id = event.get('entity_id')
        if not entity_id:
            return
        
        for feature_name, computer in self.feature_computers.items():
            try:
                value = computer(event, list(self.event_buffer))
                
                if value is not None:
                    feature = StreamFeature(
                        feature_name=feature_name,
                        entity_id=entity_id,
                        value=value,
                        timestamp=datetime.now(),
                        freshness_ms=0.0,
                        source='stream'
                    )
                    
                    self.computed_features[entity_id].append(feature)
            
            except Exception as e:
                print(f"Error computing feature {feature_name}: {e}")
    
    def get_features(self, entity_id: str,
                    feature_names: List[str] = None,
                    max_age_seconds: int = 60) -> Dict[str, StreamFeature]:
        """Get latest features for entity."""
        cutoff = datetime.now() - timedelta(seconds=max_age_seconds)
        
        features = self.computed_features.get(entity_id, [])
        
        # Filter by time and feature names
        recent_features = [
            f for f in features
            if f.timestamp > cutoff and
            (feature_names is None or f.feature_name in feature_names)
        ]
        
        # Get latest for each feature
        latest = {}
        for f in recent_features:
            if f.feature_name not in latest or f.timestamp > latest[f.feature_name].timestamp:
                latest[f.feature_name] = f
        
        return latest
    
    def window_aggregate(self, entity_id: str,
                        feature_name: str,
                        window_id: str,
                        agg_func: str = 'sum') -> Optional[float]:
        """
        Compute windowed aggregation.
        
        Args:
            entity_id: Entity identifier
            feature_name: Feature to aggregate
            window_id: Window configuration ID
            agg_func: 'sum', 'avg', 'count', 'min', 'max'
        """
        window = self.windows.get(window_id)
        if not window:
            return None
        
        # Get events in window
        cutoff = datetime.now() - timedelta(seconds=window.window_size_seconds)
        
        features = self.computed_features.get(entity_id, [])
        window_features = [f for f in features 
                          if f.feature_name == feature_name and f.timestamp > cutoff]
        
        if not window_features:
            return None
        
        values = [f.value for f in window_features if f.value is not None]
        
        if not values:
            return None
        
        # Apply aggregation
        if agg_func == 'sum':
            return sum(values)
        elif agg_func == 'avg':
            return sum(values) / len(values)
        elif agg_func == 'count':
            return len(values)
        elif agg_func == 'min':
            return min(values)
        elif agg_func == 'max':
            return max(values)
        else:
            return None
    
    def start_processing(self):
        """Start background processing."""
        def process_loop():
            while not self._stop_event.is_set():
                # Clean old features periodically
                self._cleanup_old_features()
                time.sleep(1)
        
        self._processing_thread = threading.Thread(target=process_loop, daemon=True)
        self._processing_thread.start()
    
    def _cleanup_old_features(self, max_age_hours: int = 24):
        """Clean up old feature values."""
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        
        for entity_id in self.computed_features:
            self.computed_features[entity_id] = [
                f for f in self.computed_features[entity_id]
                if f.timestamp > cutoff
            ]


class ComplexEventProcessor:
    """Detect complex patterns in event streams."""
    
    def __init__(self):
        self.patterns: Dict[str, Dict] = {}
        self.detections: List[Dict] = []
    
    def define_pattern(self, pattern_id: str,
                      conditions: List[Dict],
                      within_seconds: int):
        """
        Define event pattern to detect.
        
        Example conditions:
        [
            {'event_type': 'page_view', 'url_contains': 'product'},
            {'event_type': 'add_to_cart'},
            {'event_type': 'checkout', 'within_seconds': 300}
        ]
        """
        self.patterns[pattern_id] = {
            'conditions': conditions,
            'within_seconds': within_seconds,
            'partial_matches': {}
        }
    
    def process_event(self, event: Dict) -> List[str]:
        """Process event and detect patterns. Returns list of detected pattern IDs."""
        detected = []
        entity_id = event.get('entity_id')
        
        for pattern_id, pattern in self.patterns.items():
            # Check if event matches next condition in pattern
            if entity_id not in pattern['partial_matches']:
                pattern['partial_matches'][entity_id] = {
                    'matched_events': [],
                    'start_time': datetime.now()
                }
            
            partial = pattern['partial_matches'][entity_id]
            next_condition_idx = len(partial['matched_events'])
            
            if next_condition_idx < len(pattern['conditions']):
                condition = pattern['conditions'][next_condition_idx]
                
                if self._matches_condition(event, condition):
                    partial['matched_events'].append(event)
                    
                    # Check if pattern complete
                    if len(partial['matched_events']) == len(pattern['conditions']):
                        # Check time constraint
                        elapsed = (datetime.now() - partial['start_time']).total_seconds()
                        if elapsed <= pattern['within_seconds']:
                            detected.append(pattern_id)
                            
                            self.detections.append({
                                'pattern_id': pattern_id,
                                'entity_id': entity_id,
                                'events': partial['matched_events'],
                                'detected_at': datetime.now()
                            })
                        
                        # Reset partial match
                        pattern['partial_matches'][entity_id] = {
                            'matched_events': [],
                            'start_time': datetime.now()
                        }
        
        return detected
    
    def _matches_condition(self, event: Dict, condition: Dict) -> bool:
        """Check if event matches condition."""
        for key, value in condition.items():
            if key == 'within_seconds':
                continue
            
            if key not in event:
                return False
            
            if isinstance(value, str) and value.startswith('*') and value.endswith('*'):
                # Contains match
                search_term = value.strip('*')
                if search_term not in str(event[key]):
                    return False
            elif event[key] != value:
                return False
        
        return True


class FeatureFreshnessMonitor:
    """Monitor feature freshness and quality."""
    
    def __init__(self):
        self.freshness_metrics: Dict[str, List[Dict]] = defaultdict(list)
        self.sla_violations: List[Dict] = []
    
    def record_freshness(self, feature_name: str,
                        entity_id: str,
                        freshness_ms: float):
        """Record feature freshness."""
        self.freshness_metrics[feature_name].append({
            'entity_id': entity_id,
            'freshness_ms': freshness_ms,
            'timestamp': datetime.now()
        })
    
    def check_freshness_sla(self, feature_name: str,
                           max_latency_ms: float) -> bool:
        """Check if feature meets freshness SLA."""
        recent = self.freshness_metrics[feature_name][-100:]  # Last 100 records
        
        if not recent:
            return True
        
        violations = [m for m in recent if m['freshness_ms'] > max_latency_ms]
        violation_rate = len(violations) / len(recent)
        
        if violation_rate > 0.05:  # More than 5% violations
            self.sla_violations.append({
                'feature_name': feature_name,
                'violation_rate': violation_rate,
                'max_latency_ms': max_latency_ms,
                'detected_at': datetime.now()
            })
            return False
        
        return True
    
    def get_freshness_stats(self, feature_name: str,
                           hours: int = 24) -> Dict[str, Any]:
        """Get freshness statistics."""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        metrics = [m for m in self.freshness_metrics[feature_name]
                  if m['timestamp'] > cutoff]
        
        if not metrics:
            return {'message': 'No data'}
        
        latencies = [m['freshness_ms'] for m in metrics]
        
        return {
            'feature_name': feature_name,
            'period_hours': hours,
            'avg_latency_ms': sum(latencies) / len(latencies),
            'p50_latency_ms': np.percentile(latencies, 50),
            'p95_latency_ms': np.percentile(latencies, 95),
            'p99_latency_ms': np.percentile(latencies, 99),
            'max_latency_ms': max(latencies),
            'sla_violations': len(self.sla_violations)
        }


# Pre-built feature computers
def count_events_computer(event: Dict, history: List[Dict]) -> int:
    """Count events for entity."""
    entity_id = event.get('entity_id')
    return len([e for e in history if e.get('entity_id') == entity_id])


def sum_metric_computer(metric_field: str):
    """Create computer that sums a metric field."""
    def computer(event: Dict, history: List[Dict]) -> float:
        entity_id = event.get('entity_id')
        entity_events = [e for e in history if e.get('entity_id') == entity_id]
        values = [e.get(metric_field, 0) for e in entity_events if metric_field in e]
        return sum(values) if values else 0
    return computer


def time_since_last_event_computer(event: Dict, history: List[Dict]) -> Optional[float]:
    """Compute time since last event in seconds."""
    entity_id = event.get('entity_id')
    entity_events = [e for e in history 
                     if e.get('entity_id') == entity_id and 'timestamp' in e]
    
    if len(entity_events) < 2:
        return None
    
    # Sort by timestamp
    sorted_events = sorted(entity_events, key=lambda x: x['timestamp'])
    
    # Time since previous event
    current_time = event.get('timestamp', datetime.now())
    last_time = sorted_events[-2]['timestamp']
    
    return (current_time - last_time).total_seconds()


# Global instances
stream_processor = StreamProcessor()
cep_engine = ComplexEventProcessor()
freshness_monitor = FeatureFreshnessMonitor()


# Convenience functions
def ingest_stream_event(entity_id: str, event_type: str,
                       properties: Dict):
    """Quick function to ingest event."""
    event = {
        'entity_id': entity_id,
        'event_type': event_type,
        'timestamp': datetime.now(),
        **properties
    }
    stream_processor.ingest_event(event)


def get_realtime_features(entity_id: str,
                         feature_names: List[str] = None) -> Dict:
    """Quick function to get real-time features."""
    features = stream_processor.get_features(entity_id, feature_names)
    return {name: f.value for name, f in features.items()}


def create_sliding_window_feature(entity_id: str,
                                 feature_name: str,
                                 window_seconds: int,
                                 agg_func: str = 'sum') -> Optional[float]:
    """Quick function for windowed aggregation."""
    window_id = f"window_{window_seconds}"
    if window_id not in stream_processor.windows:
        stream_processor.create_window(
            window_id, WindowType.SLIDING, window_seconds
        )
    
    return stream_processor.window_aggregate(
        entity_id, feature_name, window_id, agg_func
    )

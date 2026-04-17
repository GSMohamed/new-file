"""
Real-time Analytics Engine Module
Streaming analytics, Complex Event Processing (CEP), and live dashboards
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import deque, defaultdict
import threading
import time
import json


class StreamEventType(Enum):
    """Types of stream events."""
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    AGGREGATE = "aggregate"
    ALERT = "alert"


class WindowType(Enum):
    """Window types for stream processing."""
    TUMBLING = "tumbling"
    SLIDING = "sliding"
    SESSION = "session"
    GLOBAL = "global"


@dataclass
class StreamEvent:
    """Event in data stream."""
    event_id: str
    event_type: StreamEventType
    timestamp: datetime
    data: Dict[str, Any]
    source: str
    partition_key: Optional[str]
    watermark: Optional[datetime] = None


@dataclass
class WindowResult:
    """Result from windowed aggregation."""
    window_start: datetime
    window_end: datetime
    aggregation_type: str
    value: Any
    count: int
    metrics: Dict[str, Any]


@dataclass
class CEPEvent:
    """Complex Event Processing event."""
    event_id: str
    event_type: str
    timestamp: datetime
    attributes: Dict[str, Any]
    matched_pattern: Optional[str]
    priority: int


@dataclass
class LiveDashboardMetric:
    """Metric for live dashboard."""
    metric_id: str
    metric_name: str
    value: Any
    timestamp: datetime
    dimension: Dict[str, str]
    trend: str  # 'up', 'down', 'stable'


class StreamProcessor:
    """Process streaming data in real-time."""
    
    def __init__(self, buffer_size: int = 10000):
        self.event_buffer: deque = deque(maxlen=buffer_size)
        self.processors: Dict[str, Callable] = {}
        self.active_windows: Dict[str, List[Dict]] = defaultdict(list)
        self.aggregated_results: List[WindowResult] = []
        self._processing_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.processing_stats = {'processed': 0, 'errors': 0}
    
    def register_processor(self, processor_id: str,
                          processor_func: Callable,
                          filter_condition: Dict = None):
        """Register a stream processor."""
        self.processors[processor_id] = {
            'function': processor_func,
            'filter': filter_condition
        }
    
    def ingest_event(self, event: StreamEvent) -> bool:
        """Ingest event into stream."""
        try:
            self.event_buffer.append(event)
            return True
        except:
            return False
    
    def start_processing(self, interval_seconds: float = 1.0):
        """Start background stream processing."""
        def process_loop():
            while not self._stop_event.is_set():
                self._process_batch()
                time.sleep(interval_seconds)
        
        self._processing_thread = threading.Thread(target=process_loop, daemon=True)
        self._processing_thread.start()
    
    def stop_processing(self):
        """Stop stream processing."""
        self._stop_event.set()
    
    def _process_batch(self, batch_size: int = 100):
        """Process a batch of events."""
        events_to_process = []
        
        # Get batch from buffer
        for _ in range(min(batch_size, len(self.event_buffer))):
            try:
                event = self.event_buffer.popleft()
                events_to_process.append(event)
            except:
                break
        
        # Process each event
        for event in events_to_process:
            for processor_id, processor in self.processors.items():
                try:
                    # Check filter condition
                    if processor['filter']:
                        if not self._matches_filter(event, processor['filter']):
                            continue
                    
                    # Process event
                    processor['function'](event)
                    self.processing_stats['processed'] += 1
                
                except Exception as e:
                    self.processing_stats['errors'] += 1
    
    def _matches_filter(self, event: StreamEvent,
                       filter_condition: Dict) -> bool:
        """Check if event matches filter condition."""
        for key, value in filter_condition.items():
            if key == 'event_type':
                if event.event_type.value != value:
                    return False
            elif key == 'source':
                if event.source != value:
                    return False
            elif key in event.data:
                if event.data[key] != value:
                    return False
        return True
    
    def create_window(self, window_id: str,
                     window_type: WindowType,
                     window_size_seconds: int,
                     slide_seconds: int = None):
        """Create window for aggregation."""
        self.active_windows[window_id] = {
            'type': window_type,
            'size': window_size_seconds,
            'slide': slide_seconds,
            'events': [],
            'last_emit': datetime.now()
        }
    
    def window_aggregate(self, window_id: str,
                        aggregation_func: str = 'count') -> Optional[WindowResult]:
        """Aggregate events in window."""
        window = self.active_windows.get(window_id)
        if not window:
            return None
        
        now = datetime.now()
        cutoff = now - timedelta(seconds=window['size'])
        
        # Filter events in window
        window_events = [
            e for e in window['events']
            if e.timestamp >= cutoff
        ]
        
        if not window_events:
            return None
        
        # Calculate aggregation
        if aggregation_func == 'count':
            value = len(window_events)
        elif aggregation_func == 'sum':
            values = [e.data.get('value', 0) for e in window_events]
            value = sum(values)
        elif aggregation_func == 'avg':
            values = [e.data.get('value', 0) for e in window_events]
            value = np.mean(values) if values else 0
        elif aggregation_func == 'max':
            values = [e.data.get('value', 0) for e in window_events]
            value = max(values) if values else 0
        else:
            value = len(window_events)
        
        result = WindowResult(
            window_start=cutoff,
            window_end=now,
            aggregation_type=aggregation_func,
            value=value,
            count=len(window_events),
            metrics={'unique_sources': len(set(e.source for e in window_events))}
        )
        
        # Clean old events
        window['events'] = window_events
        window['last_emit'] = now
        
        self.aggregated_results.append(result)
        
        return result


class ComplexEventProcessor:
    """Complex Event Processing engine."""
    
    def __init__(self):
        self.patterns: Dict[str, Dict] = {}
        self.pattern_matches: List[CEPEvent] = []
        self.event_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
    
    def define_pattern(self, pattern_id: str,
                    pattern_sequence: List[Dict],
                    within_seconds: int,
                    action: str = None):
        """Define event pattern to detect.
        
        pattern_sequence: List of event conditions in order
        Example: [
            {'event_type': 'login', 'status': 'failed'},
            {'event_type': 'login', 'status': 'failed'},
            {'event_type': 'login', 'status': 'success'}
        ]
        """
        self.patterns[pattern_id] = {
            'sequence': pattern_sequence,
            'within_seconds': within_seconds,
            'action': action,
            'partial_matches': {}
        }
    
    def process_event(self, event: StreamEvent) -> List[CEPEvent]:
        """Process event and detect patterns."""
        matched_events = []
        
        # Store in history
        self.event_history[event.source].append(event)
        
        # Check each pattern
        for pattern_id, pattern_def in self.patterns.items():
            match = self._check_pattern_match(event, pattern_id, pattern_def)
            if match:
                matched_events.append(match)
        
        return matched_events
    
    def _check_pattern_match(self, event: StreamEvent,
                           pattern_id: str,
                           pattern_def: Dict) -> Optional[CEPEvent]:
        """Check if event completes or advances a pattern."""
        sequence = pattern_def['sequence']
        within_seconds = pattern_def['within_seconds']
        
        # Get or initialize partial match for this source
        source_key = f"{pattern_id}_{event.source}"
        
        if source_key not in pattern_def['partial_matches']:
            pattern_def['partial_matches'][source_key] = {
                'matched_events': [],
                'start_time': event.timestamp,
                'current_step': 0
            }
        
        partial = pattern_def['partial_matches'][source_key]
        current_step = partial['current_step']
        
        # Check time constraint
        elapsed = (event.timestamp - partial['start_time']).total_seconds()
        if elapsed > within_seconds:
            # Reset
            partial['matched_events'] = [event]
            partial['start_time'] = event.timestamp
            partial['current_step'] = 0
            current_step = 0
        
        # Check if event matches current step
        expected = sequence[current_step]
        if self._event_matches_condition(event, expected):
            partial['matched_events'].append(event)
            partial['current_step'] += 1
            
            # Check if pattern complete
            if partial['current_step'] >= len(sequence):
                # Pattern matched!
                cep_event = CEPEvent(
                    event_id=f"cep_{pattern_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    event_type=pattern_id,
                    timestamp=datetime.now(),
                    attributes={'matched_sequence': partial['matched_events']},
                    matched_pattern=pattern_id,
                    priority=1
                )
                
                self.pattern_matches.append(cep_event)
                
                # Reset partial match
                del pattern_def['partial_matches'][source_key]
                
                return cep_event
        
        return None
    
    def _event_matches_condition(self, event: StreamEvent,
                               condition: Dict) -> bool:
        """Check if event matches condition."""
        for key, value in condition.items():
            if key == 'event_type':
                if event.event_type.value != value:
                    return False
            elif key == 'source':
                if event.source != value:
                    return False
            elif key in event.data:
                if event.data[key] != value:
                    return False
            else:
                return False
        return True
    
    def get_detected_patterns(self, pattern_id: str = None,
                            since: datetime = None) -> List[CEPEvent]:
        """Get detected pattern matches."""
        matches = self.pattern_matches
        
        if pattern_id:
            matches = [m for m in matches if m.matched_pattern == pattern_id]
        
        if since:
            matches = [m for m in matches if m.timestamp >= since]
        
        return sorted(matches, key=lambda x: x.timestamp, reverse=True)


class LiveDashboardEngine:
    """Generate live dashboard metrics."""
    
    def __init__(self):
        self.metrics: Dict[str, LiveDashboardMetric] = {}
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.dashboards: Dict[str, Dict] = {}
    
    def register_metric(self, metric_id: str,
                     metric_name: str,
                     calculation_func: Callable,
                     dimensions: List[str] = None):
        """Register metric for live dashboard."""
        self.metrics[metric_id] = {
            'metric_id': metric_id,
            'metric_name': metric_name,
            'calculation': calculation_func,
            'dimensions': dimensions or [],
            'last_value': None,
            'last_update': None
        }
    
    def update_metric(self, metric_id: str,
                     data: Any) -> LiveDashboardMetric:
        """Update metric value."""
        metric_def = self.metrics.get(metric_id)
        if not metric_def:
            return None
        
        # Calculate new value
        new_value = metric_def['calculation'](data)
        
        # Determine trend
        trend = 'stable'
        if metric_def['last_value'] is not None:
            if isinstance(new_value, (int, float)):
                diff = new_value - metric_def['last_value']
                if abs(diff) / (abs(metric_def['last_value']) + 1e-10) > 0.05:
                    trend = 'up' if diff > 0 else 'down'
        
        dashboard_metric = LiveDashboardMetric(
            metric_id=metric_id,
            metric_name=metric_def['metric_name'],
            value=new_value,
            timestamp=datetime.now(),
            dimension={d: str(data.get(d, 'unknown')) for d in metric_def['dimensions']},
            trend=trend
        )
        
        # Store
        self.metric_history[metric_id].append({
            'value': new_value,
            'timestamp': dashboard_metric.timestamp
        })
        
        metric_def['last_value'] = new_value
        metric_def['last_update'] = datetime.now()
        
        return dashboard_metric
    
    def get_dashboard_snapshot(self, metric_ids: List[str] = None) -> Dict[str, Any]:
        """Get current dashboard snapshot."""
        if metric_ids is None:
            metric_ids = list(self.metrics.keys())
        
        snapshot = {
            'timestamp': datetime.now(),
            'metrics': {}
        }
        
        for metric_id in metric_ids:
            metric_def = self.metrics.get(metric_id)
            if metric_def:
                history = list(self.metric_history[metric_id])
                
                snapshot['metrics'][metric_id] = {
                    'name': metric_def['metric_name'],
                    'current_value': metric_def['last_value'],
                    'last_update': metric_def['last_update'],
                    'history': history[-10:],  # Last 10 points
                    'statistics': self._calculate_stats(history)
                }
        
        return snapshot
    
    def _calculate_stats(self, history: List[Dict]) -> Dict[str, Any]:
        """Calculate statistics from history."""
        if not history:
            return {}
        
        values = [h['value'] for h in history if isinstance(h['value'], (int, float))]
        
        if not values:
            return {}
        
        return {
            'avg': np.mean(values),
            'min': np.min(values),
            'max': np.max(values),
            'current': values[-1] if values else None,
            'change': values[-1] - values[0] if len(values) > 1 else 0
        }
    
    def create_dashboard(self, dashboard_id: str,
                        name: str,
                        metric_ids: List[str],
                        refresh_seconds: int = 5):
        """Create live dashboard configuration."""
        self.dashboards[dashboard_id] = {
            'dashboard_id': dashboard_id,
            'name': name,
            'metrics': metric_ids,
            'refresh_interval': refresh_seconds,
            'created_at': datetime.now()
        }
        
        return self.dashboards[dashboard_id]
    
    def get_dashboard_data(self, dashboard_id: str) -> Dict[str, Any]:
        """Get data for specific dashboard."""
        dashboard = self.dashboards.get(dashboard_id)
        if not dashboard:
            return {'error': 'Dashboard not found'}
        
        return {
            'dashboard': dashboard,
            'metrics': self.get_dashboard_snapshot(dashboard['metrics'])
        }


class RealTimeAggregator:
    """Real-time data aggregation."""
    
    def __init__(self):
        self.aggregations: Dict[str, Dict] = {}
        self.running_totals: Dict[str, Any] = {}
    
    def create_aggregation(self, agg_id: str,
                          group_by: List[str],
                          measures: List[Dict]):
        """Create real-time aggregation.
        
        measures: [{'field': 'amount', 'agg': 'sum'}]
        """
        self.aggregations[agg_id] = {
            'group_by': group_by,
            'measures': measures,
            'groups': defaultdict(lambda: {m['field']: 0 for m in measures})
        }
    
    def process_for_aggregation(self, agg_id: str, event: StreamEvent):
        """Process event for aggregation."""
        agg = self.aggregations.get(agg_id)
        if not agg:
            return
        
        # Create group key
        group_key = tuple(event.data.get(g, 'unknown') for g in agg['group_by'])
        
        # Update measures
        for measure in agg['measures']:
            field = measure['field']
            value = event.data.get(field, 0)
            
            if measure['agg'] == 'sum':
                agg['groups'][group_key][field] += value
            elif measure['agg'] == 'count':
                agg['groups'][group_key][field] += 1
            elif measure['agg'] == 'max':
                agg['groups'][group_key][field] = max(agg['groups'][group_key][field], value)
            elif measure['agg'] == 'min':
                if agg['groups'][group_key][field] == 0:
                    agg['groups'][group_key][field] = value
                else:
                    agg['groups'][group_key][field] = min(agg['groups'][group_key][field], value)
    
    def get_aggregation_result(self, agg_id: str) -> pd.DataFrame:
        """Get current aggregation result."""
        agg = self.aggregations.get(agg_id)
        if not agg:
            return pd.DataFrame()
        
        rows = []
        for group_key, values in agg['groups'].items():
            row = dict(zip(agg['group_by'], group_key))
            row.update(values)
            rows.append(row)
        
        return pd.DataFrame(rows)


# Global instances
stream_processor = StreamProcessor()
cep_engine = ComplexEventProcessor()
live_dashboard = LiveDashboardEngine()
realtime_aggregator = RealTimeAggregator()


# Convenience functions
def ingest_stream_event(event_type: str,
                       data: Dict,
                       source: str) -> bool:
    """Quick function to ingest event."""
    event = StreamEvent(
        event_id=f"evt_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        event_type=StreamEventType(event_type),
        timestamp=datetime.now(),
        data=data,
        source=source,
        partition_key=None
    )
    return stream_processor.ingest_event(event)


def define_cep_pattern(pattern_id: str,
                     sequence: List[Dict],
                     within_seconds: int):
    """Quick function to define CEP pattern."""
    cep_engine.define_pattern(pattern_id, sequence, within_seconds)


def create_live_metric(metric_id: str,
                      name: str,
                      calc_func: Callable):
    """Quick function to create live metric."""
    live_dashboard.register_metric(metric_id, name, calc_func)


def get_live_dashboard(dashboard_id: str = None) -> Dict:
    """Quick function to get dashboard data."""
    if dashboard_id:
        return live_dashboard.get_dashboard_data(dashboard_id)
    return live_dashboard.get_dashboard_snapshot()

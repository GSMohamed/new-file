"""
Performance Analytics Dashboard Module
Provides query performance tracking, cache metrics, and system analytics
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque, defaultdict
import psutil
import time


@dataclass
class QueryMetrics:
    """Query performance metrics."""
    query_id: str
    query_text: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    rows_scanned: int = 0
    rows_returned: int = 0
    memory_used_mb: float = 0.0
    cpu_percent: float = 0.0
    cache_hit: bool = False
    cache_size_mb: float = 0.0
    user_id: str = "anonymous"
    dataset_id: Optional[str] = None


@dataclass
class CacheMetrics:
    """Cache performance metrics."""
    timestamp: datetime
    hits: int
    misses: int
    hit_rate: float
    size_mb: float
    entries_count: int
    evictions: int
    avg_retention_seconds: float


@dataclass
class SystemMetrics:
    """System performance metrics."""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    active_connections: int
    queue_depth: int
    throughput_qps: float


class QueryProfiler:
    """Profile and track query performance."""
    
    def __init__(self, max_history: int = 10000):
        self.query_history: deque = deque(maxlen=max_history)
        self.slow_queries: deque = deque(maxlen=100)
        self.query_patterns: Dict[str, List[QueryMetrics]] = defaultdict(list)
    
    def start_query(self, query_id: str, query_text: str,
                   user_id: str = "anonymous",
                   dataset_id: str = None) -> QueryMetrics:
        """Start tracking a query."""
        metrics = QueryMetrics(
            query_id=query_id,
            query_text=query_text[:200],  # Truncate
            start_time=datetime.now(),
            user_id=user_id,
            dataset_id=dataset_id
        )
        return metrics
    
    def end_query(self, metrics: QueryMetrics,
                 rows_scanned: int = 0,
                 rows_returned: int = 0,
                 cache_hit: bool = False) -> QueryMetrics:
        """End tracking a query."""
        metrics.end_time = datetime.now()
        metrics.duration_ms = (metrics.end_time - metrics.start_time).total_seconds() * 1000
        metrics.rows_scanned = rows_scanned
        metrics.rows_returned = rows_returned
        metrics.cache_hit = cache_hit
        
        # Get system metrics at end
        metrics.cpu_percent = psutil.cpu_percent(interval=0.1)
        metrics.memory_used_mb = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Store metrics
        self.query_history.append(metrics)
        
        # Track slow queries (>1 second)
        if metrics.duration_ms > 1000:
            self.slow_queries.append(metrics)
        
        # Track by pattern (query hash)
        query_hash = self._hash_query(metrics.query_text)
        self.query_patterns[query_hash].append(metrics)
        
        return metrics
    
    def _hash_query(self, query_text: str) -> str:
        """Generate hash for query pattern."""
        import hashlib
        # Normalize query (remove specific values)
        normalized = query_text.lower().strip()
        return hashlib.md5(normalized.encode()).hexdigest()[:12]
    
    def get_slow_queries(self, threshold_ms: float = 1000,
                        limit: int = 10) -> List[QueryMetrics]:
        """Get slowest queries."""
        slow = [q for q in self.query_history if q.duration_ms > threshold_ms]
        return sorted(slow, key=lambda x: x.duration_ms, reverse=True)[:limit]
    
    def get_query_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get query statistics for period."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [q for q in self.query_history if q.start_time > cutoff]
        
        if not recent:
            return {'message': 'No queries in specified period'}
        
        durations = [q.duration_ms for q in recent]
        cache_hits = sum(1 for q in recent if q.cache_hit)
        
        return {
            'period_hours': hours,
            'total_queries': len(recent),
            'avg_duration_ms': np.mean(durations),
            'p50_duration_ms': np.percentile(durations, 50),
            'p95_duration_ms': np.percentile(durations, 95),
            'p99_duration_ms': np.percentile(durations, 99),
            'max_duration_ms': max(durations),
            'cache_hit_rate': cache_hits / len(recent),
            'slow_queries': len([q for q in recent if q.duration_ms > 1000]),
            'total_rows_scanned': sum(q.rows_scanned for q in recent),
            'total_rows_returned': sum(q.rows_returned for q in recent)
        }
    
    def get_user_stats(self, hours: int = 24) -> Dict[str, Dict[str, Any]]:
        """Get statistics per user."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [q for q in self.query_history if q.start_time > cutoff]
        
        user_stats = defaultdict(lambda: {'count': 0, 'total_duration': 0})
        
        for query in recent:
            user_stats[query.user_id]['count'] += 1
            user_stats[query.user_id]['total_duration'] += query.duration_ms
        
        # Calculate averages
        for user_id, stats in user_stats.items():
            stats['avg_duration'] = stats['total_duration'] / stats['count']
        
        return dict(user_stats)


class CacheAnalyzer:
    """Analyze cache performance."""
    
    def __init__(self):
        self.metrics_history: deque = deque(maxlen=1000)
        self.cache_ops: deque = deque(maxlen=10000)
    
    def record_operation(self, operation: str, key: str,
                        size_bytes: int = 0,
                        hit: bool = None):
        """Record cache operation."""
        self.cache_ops.append({
            'timestamp': datetime.now(),
            'operation': operation,
            'key': key,
            'size_bytes': size_bytes,
            'hit': hit
        })
    
    def record_metrics(self, hits: int, misses: int,
                      size_mb: float, entries: int):
        """Record cache metrics snapshot."""
        total = hits + misses
        hit_rate = hits / total if total > 0 else 0
        
        metrics = CacheMetrics(
            timestamp=datetime.now(),
            hits=hits,
            misses=misses,
            hit_rate=hit_rate,
            size_mb=size_mb,
            entries_count=entries,
            evictions=0,
            avg_retention_seconds=0
        )
        
        self.metrics_history.append(metrics)
    
    def get_cache_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get cache statistics."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [m for m in self.metrics_history if m.timestamp > cutoff]
        
        if not recent:
            return {'message': 'No cache metrics in period'}
        
        avg_hit_rate = np.mean([m.hit_rate for m in recent])
        avg_size = np.mean([m.size_mb for m in recent])
        
        return {
            'period_hours': hours,
            'samples': len(recent),
            'avg_hit_rate': avg_hit_rate,
            'avg_size_mb': avg_size,
            'avg_entries': np.mean([m.entries_count for m in recent]),
            'total_hits': sum(m.hits for m in recent),
            'total_misses': sum(m.misses for m in recent),
            'recommendation': self._get_recommendation(avg_hit_rate)
        }
    
    def _get_recommendation(self, hit_rate: float) -> str:
        """Get cache optimization recommendation."""
        if hit_rate < 0.5:
            return "Consider increasing cache size or TTL"
        elif hit_rate > 0.9:
            return "Cache performing excellently"
        else:
            return "Cache performance is good"
    
    def get_top_keys(self, limit: int = 20) -> List[Dict]:
        """Get most frequently accessed keys."""
        key_stats = defaultdict(lambda: {'hits': 0, 'misses': 0, 'size': 0})
        
        for op in self.cache_ops:
            key = op['key']
            if op['operation'] == 'get':
                if op['hit']:
                    key_stats[key]['hits'] += 1
                else:
                    key_stats[key]['misses'] += 1
            elif op['operation'] == 'set':
                key_stats[key]['size'] = op['size_bytes']
        
        # Sort by total accesses
        sorted_keys = sorted(
            key_stats.items(),
            key=lambda x: x[1]['hits'] + x[1]['misses'],
            reverse=True
        )[:limit]
        
        return [
            {
                'key': k,
                'hits': v['hits'],
                'misses': v['misses'],
                'hit_rate': v['hits'] / (v['hits'] + v['misses']) if (v['hits'] + v['misses']) > 0 else 0,
                'size_mb': v['size'] / 1024 / 1024
            }
            for k, v in sorted_keys
        ]


class SystemMonitor:
    """Monitor system resources."""
    
    def __init__(self):
        self.metrics_history: deque = deque(maxlen=1000)
        self._start_monitoring()
    
    def _start_monitoring(self):
        """Start background monitoring."""
        # In production, would run in separate thread
        pass
    
    def capture_snapshot(self) -> SystemMetrics:
        """Capture current system metrics."""
        metrics = SystemMetrics(
            timestamp=datetime.now(),
            cpu_percent=psutil.cpu_percent(interval=1),
            memory_percent=psutil.virtual_memory().percent,
            disk_usage_percent=psutil.disk_usage('/').percent,
            active_connections=0,  # Would get from connection pool
            queue_depth=0,  # Would get from job queue
            throughput_qps=0  # Would calculate from recent queries
        )
        
        self.metrics_history.append(metrics)
        return metrics
    
    def get_system_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get system statistics."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [m for m in self.metrics_history if m.timestamp > cutoff]
        
        if not recent:
            return {'message': 'No system metrics in period'}
        
        return {
            'period_hours': hours,
            'samples': len(recent),
            'avg_cpu': np.mean([m.cpu_percent for m in recent]),
            'max_cpu': max([m.cpu_percent for m in recent]),
            'avg_memory': np.mean([m.memory_percent for m in recent]),
            'max_memory': max([m.memory_percent for m in recent]),
            'avg_disk': np.mean([m.disk_usage_percent for m in recent]),
            'current_status': self._assess_status(recent[-1] if recent else None)
        }
    
    def _assess_status(self, metrics: SystemMetrics) -> str:
        """Assess system health status."""
        if not metrics:
            return "unknown"
        
        if metrics.cpu_percent > 90 or metrics.memory_percent > 90:
            return "critical"
        elif metrics.cpu_percent > 70 or metrics.memory_percent > 70:
            return "warning"
        else:
            return "healthy"
    
    def get_resource_timeline(self, hours: int = 24) -> pd.DataFrame:
        """Get resource usage timeline."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [m for m in self.metrics_history if m.timestamp > cutoff]
        
        if not recent:
            return pd.DataFrame()
        
        return pd.DataFrame([
            {
                'timestamp': m.timestamp,
                'cpu': m.cpu_percent,
                'memory': m.memory_percent,
                'disk': m.disk_usage_percent
            }
            for m in recent
        ])


class PerformanceDashboard:
    """Create performance dashboard visualizations."""
    
    def __init__(self, query_profiler: QueryProfiler,
                 cache_analyzer: CacheAnalyzer,
                 system_monitor: SystemMonitor):
        self.query_profiler = query_profiler
        self.cache_analyzer = cache_analyzer
        self.system_monitor = system_monitor
    
    def create_overview_dashboard(self) -> go.Figure:
        """Create main performance overview dashboard."""
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Query Performance',
                'Cache Hit Rate',
                'System Resources',
                'Slow Queries'
            )
        )
        
        # Query Performance
        query_stats = self.query_profiler.get_query_stats(hours=1)
        if 'avg_duration_ms' in query_stats:
            fig.add_trace(
                go.Indicator(
                    mode="number+delta",
                    value=query_stats['avg_duration_ms'],
                    title={'text': "Avg Query Time (ms)"},
                    number={'font': {'size': 40}}
                ),
                row=1, col=1
            )
        
        # Cache Hit Rate
        cache_stats = self.cache_analyzer.get_cache_stats(hours=1)
        if 'avg_hit_rate' in cache_stats:
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=cache_stats['avg_hit_rate'] * 100,
                    title={'text': "Cache Hit Rate %"},
                    gauge={'axis': {'range': [None, 100]},
                           'bar': {'color': "#4ade80"}}
                ),
                row=1, col=2
            )
        
        # System Resources
        system_stats = self.system_monitor.get_system_stats(hours=1)
        if 'avg_cpu' in system_stats:
            fig.add_trace(
                go.Bar(
                    x=['CPU', 'Memory', 'Disk'],
                    y=[system_stats['avg_cpu'], 
                       system_stats['avg_memory'],
                       system_stats['avg_disk']],
                    marker_color=['#60a5fa', '#f472b6', '#fbbf24']
                ),
                row=2, col=1
            )
        
        # Slow Queries Count
        if 'slow_queries' in query_stats:
            fig.add_trace(
                go.Indicator(
                    mode="number",
                    value=query_stats['slow_queries'],
                    title={'text': "Slow Queries (>1s)"},
                    number={'font': {'color': '#ef4444' if query_stats['slow_queries'] > 10 else '#4ade80'}}
                ),
                row=2, col=2
            )
        
        fig.update_layout(
            title_text="Performance Dashboard",
            template='plotly_dark',
            height=800
        )
        
        return fig
    
    def create_query_timeline(self, hours: int = 24) -> go.Figure:
        """Create query performance timeline."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [q for q in self.query_profiler.query_history 
                 if q.start_time > cutoff]
        
        if not recent:
            return go.Figure()
        
        df = pd.DataFrame([
            {
                'timestamp': q.start_time,
                'duration': q.duration_ms,
                'cache_hit': q.cache_hit
            }
            for q in recent
        ])
        
        fig = px.scatter(df, x='timestamp', y='duration',
                        color='cache_hit',
                        title='Query Duration Timeline',
                        labels={'duration': 'Duration (ms)', 'cache_hit': 'Cache Hit'})
        
        fig.update_layout(template='plotly_dark')
        return fig
    
    def create_cache_analysis(self) -> go.Figure:
        """Create cache performance analysis."""
        stats = self.cache_analyzer.get_cache_stats(hours=24)
        top_keys = self.cache_analyzer.get_top_keys(10)
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=('Cache Hit/Miss', 'Top Keys by Access'),
            specs=[[{"type": "pie"}, {"type": "bar"}]]
        )
        
        if 'total_hits' in stats and 'total_misses' in stats:
            fig.add_trace(
                go.Pie(
                    labels=['Hits', 'Misses'],
                    values=[stats['total_hits'], stats['total_misses']],
                    marker_colors=['#4ade80', '#f87171']
                ),
                row=1, col=1
            )
        
        if top_keys:
            fig.add_trace(
                go.Bar(
                    x=[k['key'][:20] for k in top_keys],
                    y=[k['hits'] for k in top_keys],
                    name='Hits',
                    marker_color='#60a5fa'
                ),
                row=1, col=2
            )
        
        fig.update_layout(
            title_text="Cache Performance",
            template='plotly_dark'
        )
        
        return fig


# Global instances
query_profiler = QueryProfiler()
cache_analyzer = CacheAnalyzer()
system_monitor = SystemMonitor()
performance_dashboard = PerformanceDashboard(
    query_profiler, cache_analyzer, system_monitor
)


# Convenience functions
def track_query(query_id: str, query_text: str) -> QueryMetrics:
    """Quick function to start tracking query."""
    return query_profiler.start_query(query_id, query_text)


def end_tracked_query(metrics: QueryMetrics, **kwargs) -> QueryMetrics:
    """Quick function to end query tracking."""
    return query_profiler.end_query(metrics, **kwargs)


def get_performance_summary() -> Dict[str, Any]:
    """Get quick performance summary."""
    return {
        'queries': query_profiler.get_query_stats(hours=24),
        'cache': cache_analyzer.get_cache_stats(hours=24),
        'system': system_monitor.get_system_stats(hours=24)
    }

"""
Data Observability Platform Module
Pipeline monitoring, data lineage visualization, and anomaly detection in pipelines
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict
import json


class PipelineStatus(Enum):
    """Pipeline execution status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


class DataFreshnessStatus(Enum):
    """Data freshness status."""
    FRESH = "fresh"
    STALE = "stale"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class PipelineRun:
    """Pipeline execution record."""
    run_id: str
    pipeline_id: str
    status: PipelineStatus
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    records_processed: int
    records_failed: int
    error_message: Optional[str]
    metadata: Dict[str, Any]


@dataclass
class DataLineageNode:
    """Node in data lineage graph."""
    node_id: str
    node_type: str  # 'source', 'transformation', 'destination'
    name: str
    dataset_id: Optional[str]
    properties: Dict[str, Any]
    created_at: datetime


@dataclass
class DataLineageEdge:
    """Edge in data lineage graph."""
    edge_id: str
    source_node: str
    target_node: str
    transformation_type: str
    properties: Dict[str, Any]
    created_at: datetime


@dataclass
class DataFreshnessMetric:
    """Data freshness measurement."""
    dataset_id: str
    last_updated: datetime
    update_frequency_minutes: int
    expected_update_time: datetime
    status: DataFreshnessStatus
    delay_minutes: float
    severity: str


@dataclass
class PipelineAnomaly:
    """Detected pipeline anomaly."""
    anomaly_id: str
    pipeline_id: str
    anomaly_type: str
    description: str
    severity: str
    detected_at: datetime
    affected_runs: List[str]
    metrics: Dict[str, Any]
    resolved: bool = False
    resolved_at: Optional[datetime] = None


class PipelineMonitor:
    """Monitor data pipeline executions."""
    
    def __init__(self):
        self.active_pipelines: Dict[str, Dict] = {}
        self.pipeline_runs: Dict[str, PipelineRun] = {}
        self.run_history: List[PipelineRun] = []
        self.metrics_history: Dict[str, List[Dict]] = defaultdict(list)
    
    def register_pipeline(self, pipeline_id: str,
                         name: str,
                         source_datasets: List[str],
                         target_dataset: str,
                         schedule: str = None):
        """Register a pipeline for monitoring."""
        self.active_pipelines[pipeline_id] = {
            'pipeline_id': pipeline_id,
            'name': name,
            'source_datasets': source_datasets,
            'target_dataset': target_dataset,
            'schedule': schedule,
            'registered_at': datetime.now(),
            'total_runs': 0,
            'successful_runs': 0,
            'failed_runs': 0,
            'avg_duration': 0
        }
    
    def start_run(self, pipeline_id: str,
                 metadata: Dict = None) -> str:
        """Start monitoring a pipeline run."""
        run_id = f"run_{pipeline_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        run = PipelineRun(
            run_id=run_id,
            pipeline_id=pipeline_id,
            status=PipelineStatus.RUNNING,
            started_at=datetime.now(),
            completed_at=None,
            duration_seconds=None,
            records_processed=0,
            records_failed=0,
            error_message=None,
            metadata=metadata or {}
        )
        
        self.pipeline_runs[run_id] = run
        
        return run_id
    
    def update_run(self, run_id: str,
                  records_processed: int = None,
                  records_failed: int = None,
                  status: PipelineStatus = None,
                  error_message: str = None):
        """Update pipeline run status."""
        run = self.pipeline_runs.get(run_id)
        if not run:
            return
        
        if records_processed is not None:
            run.records_processed = records_processed
        
        if records_failed is not None:
            run.records_failed = records_failed
        
        if status is not None:
            run.status = status
            
            if status in [PipelineStatus.SUCCESS, PipelineStatus.FAILED, PipelineStatus.CANCELLED]:
                run.completed_at = datetime.now()
                run.duration_seconds = (run.completed_at - run.started_at).total_seconds()
                
                # Update pipeline stats
                pipeline = self.active_pipelines.get(run.pipeline_id)
                if pipeline:
                    pipeline['total_runs'] += 1
                    if status == PipelineStatus.SUCCESS:
                        pipeline['successful_runs'] += 1
                    elif status == PipelineStatus.FAILED:
                        pipeline['failed_runs'] += 1
                    
                    # Update average duration
                    if run.duration_seconds:
                        pipeline['avg_duration'] = (
                            (pipeline['avg_duration'] * (pipeline['total_runs'] - 1) + run.duration_seconds)
                            / pipeline['total_runs']
                        )
                
                # Move to history
                self.run_history.append(run)
        
        if error_message:
            run.error_message = error_message
    
    def get_pipeline_health(self, pipeline_id: str,
                           hours: int = 24) -> Dict[str, Any]:
        """Get pipeline health metrics."""
        pipeline = self.active_pipelines.get(pipeline_id)
        if not pipeline:
            return {'error': 'Pipeline not found'}
        
        cutoff = datetime.now() - timedelta(hours=hours)
        recent_runs = [
            r for r in self.run_history
            if r.pipeline_id == pipeline_id and r.started_at > cutoff
        ]
        
        if not recent_runs:
            return {'status': 'no_data', 'pipeline': pipeline}
        
        success_rate = sum(1 for r in recent_runs if r.status == PipelineStatus.SUCCESS) / len(recent_runs)
        
        avg_duration = np.mean([r.duration_seconds for r in recent_runs if r.duration_seconds]) if recent_runs else 0
        
        return {
            'pipeline_id': pipeline_id,
            'status': 'healthy' if success_rate > 0.9 else 'degraded' if success_rate > 0.7 else 'critical',
            'success_rate': success_rate,
            'total_runs_last_24h': len(recent_runs),
            'avg_duration': avg_duration,
            'last_run': recent_runs[-1].started_at if recent_runs else None,
            'recent_failures': [
                {'run_id': r.run_id, 'error': r.error_message}
                for r in recent_runs[-5:] if r.status == PipelineStatus.FAILED
            ]
        }
    
    def get_pipeline_metrics(self, pipeline_id: str,
                          metric_type: str = 'throughput') -> List[Dict]:
        """Get pipeline performance metrics."""
        runs = [r for r in self.run_history if r.pipeline_id == pipeline_id]
        
        metrics = []
        for run in runs[-50:]:  # Last 50 runs
            if metric_type == 'throughput':
                if run.duration_seconds and run.duration_seconds > 0:
                    throughput = run.records_processed / run.duration_seconds
                    metrics.append({
                        'timestamp': run.started_at,
                        'value': throughput,
                        'run_id': run.run_id
                    })
            elif metric_type == 'duration':
                metrics.append({
                    'timestamp': run.started_at,
                    'value': run.duration_seconds or 0,
                    'run_id': run.run_id
                })
            elif metric_type == 'error_rate':
                if run.records_processed > 0:
                    error_rate = run.records_failed / run.records_processed
                    metrics.append({
                        'timestamp': run.started_at,
                        'value': error_rate,
                        'run_id': run.run_id
                    })
        
        return metrics
    
    def detect_anomalies(self, pipeline_id: str,
                        lookback_runs: int = 20) -> List[PipelineAnomaly]:
        """Detect anomalies in pipeline execution."""
        runs = [r for r in self.run_history if r.pipeline_id == pipeline_id][-lookback_runs:]
        
        if len(runs) < 5:
            return []
        
        anomalies = []
        
        # Check for duration anomalies
        durations = [r.duration_seconds for r in runs if r.duration_seconds]
        if durations:
            mean_duration = np.mean(durations)
            std_duration = np.std(durations)
            
            for run in runs:
                if run.duration_seconds and std_duration > 0:
                    z_score = (run.duration_seconds - mean_duration) / std_duration
                    if abs(z_score) > 2:  # More than 2 std devs
                        anomaly = PipelineAnomaly(
                            anomaly_id=f"anom_duration_{run.run_id}",
                            pipeline_id=pipeline_id,
                            anomaly_type='duration_spike',
                            description=f"Unusual duration: {run.duration_seconds:.1f}s (avg: {mean_duration:.1f}s)",
                            severity='warning' if abs(z_score) < 3 else 'critical',
                            detected_at=datetime.now(),
                            affected_runs=[run.run_id],
                            metrics={'duration': run.duration_seconds, 'z_score': z_score}
                        )
                        anomalies.append(anomaly)
        
        # Check for failure rate spikes
        recent_runs = runs[-10:]
        if recent_runs:
            failure_rate = sum(1 for r in recent_runs if r.status == PipelineStatus.FAILED) / len(recent_runs)
            if failure_rate > 0.3:  # More than 30% failures
                anomaly = PipelineAnomaly(
                    anomaly_id=f"anom_failures_{pipeline_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    pipeline_id=pipeline_id,
                    anomaly_type='failure_spike',
                    description=f"High failure rate: {failure_rate:.1%} in last {len(recent_runs)} runs",
                    severity='critical',
                    detected_at=datetime.now(),
                    affected_runs=[r.run_id for r in recent_runs if r.status == PipelineStatus.FAILED],
                    metrics={'failure_rate': failure_rate}
                )
                anomalies.append(anomaly)
        
        return anomalies


class LineageTracker:
    """Track and visualize data lineage."""
    
    def __init__(self):
        self.nodes: Dict[str, DataLineageNode] = {}
        self.edges: Dict[str, DataLineageEdge] = {}
        self.dataset_lineage: Dict[str, List[str]] = defaultdict(list)
    
    def register_source(self, dataset_id: str,
                       name: str,
                       source_type: str,
                       properties: Dict = None) -> str:
        """Register a data source."""
        node_id = f"source_{dataset_id}"
        
        node = DataLineageNode(
            node_id=node_id,
            node_type='source',
            name=name,
            dataset_id=dataset_id,
            properties=properties or {},
            created_at=datetime.now()
        )
        
        self.nodes[node_id] = node
        return node_id
    
    def register_transformation(self, transformation_name: str,
                               input_datasets: List[str],
                               output_dataset: str,
                               transformation_type: str,
                               properties: Dict = None) -> str:
        """Register a data transformation."""
        node_id = f"transform_{transformation_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        node = DataLineageNode(
            node_id=node_id,
            node_type='transformation',
            name=transformation_name,
            dataset_id=output_dataset,
            properties=properties or {},
            created_at=datetime.now()
        )
        
        self.nodes[node_id] = node
        
        # Create edges from inputs
        for input_ds in input_datasets:
            source_node = f"source_{input_ds}"
            if source_node in self.nodes:
                edge = DataLineageEdge(
                    edge_id=f"edge_{source_node}_{node_id}",
                    source_node=source_node,
                    target_node=node_id,
                    transformation_type=transformation_type,
                    properties={'description': f'{input_ds} -> {transformation_name}'},
                    created_at=datetime.now()
                )
                self.edges[edge.edge_id] = edge
                self.dataset_lineage[input_ds].append(output_dataset)
        
        return node_id
    
    def register_destination(self, dataset_id: str,
                            name: str,
                            destination_type: str,
                            source_dataset: str,
                            properties: Dict = None) -> str:
        """Register a data destination."""
        node_id = f"dest_{dataset_id}"
        
        node = DataLineageNode(
            node_id=node_id,
            node_type='destination',
            name=name,
            dataset_id=dataset_id,
            properties=properties or {},
            created_at=datetime.now()
        )
        
        self.nodes[node_id] = node
        
        # Create edge from source
        if source_dataset:
            source_node_id = f"source_{source_dataset}"
            if source_node_id in self.nodes:
                edge = DataLineageEdge(
                    edge_id=f"edge_{source_node_id}_{node_id}",
                    source_node=source_node_id,
                    target_node=node_id,
                    transformation_type='write',
                    properties={'destination_type': destination_type},
                    created_at=datetime.now()
                )
                self.edges[edge.edge_id] = edge
        
        return node_id
    
    def get_lineage_for_dataset(self, dataset_id: str,
                               direction: str = 'both') -> Dict[str, Any]:
        """Get lineage graph for a dataset."""
        upstream = []
        downstream = []
        
        # Find upstream (sources)
        if direction in ['upstream', 'both']:
            upstream = self._trace_upstream(dataset_id)
        
        # Find downstream (destinations)
        if direction in ['downstream', 'both']:
            downstream = self._trace_downstream(dataset_id)
        
        return {
            'dataset_id': dataset_id,
            'upstream': upstream,
            'downstream': downstream,
            'total_nodes': len(upstream) + len(downstream) + 1,
            'impact_analysis': {
                'affected_datasets': len(downstream),
                'source_datasets': len(upstream)
            }
        }
    
    def _trace_upstream(self, dataset_id: str) -> List[Dict]:
        """Trace upstream lineage."""
        upstream = []
        visited = set()
        
        # Find edges where this dataset is the target
        dataset_node = f"source_{dataset_id}"
        
        def trace(node_id, depth=0):
            if depth > 10 or node_id in visited:  # Limit depth
                return
            
            visited.add(node_id)
            
            for edge in self.edges.values():
                if edge.target_node == node_id:
                    source = self.nodes.get(edge.source_node)
                    if source:
                        upstream.append({
                            'node': source,
                            'edge': edge,
                            'depth': depth
                        })
                        trace(edge.source_node, depth + 1)
        
        trace(dataset_node)
        return upstream
    
    def _trace_downstream(self, dataset_id: str) -> List[Dict]:
        """Trace downstream lineage."""
        downstream = []
        visited = set()
        
        dataset_node = f"source_{dataset_id}"
        
        def trace(node_id, depth=0):
            if depth > 10 or node_id in visited:
                return
            
            visited.add(node_id)
            
            for edge in self.edges.values():
                if edge.source_node == node_id:
                    target = self.nodes.get(edge.target_node)
                    if target:
                        downstream.append({
                            'node': target,
                            'edge': edge,
                            'depth': depth
                        })
                        trace(edge.target_node, depth + 1)
        
        trace(dataset_node)
        return downstream
    
    def visualize_lineage(self, dataset_id: str) -> Dict[str, Any]:
        """Get lineage data for visualization."""
        lineage = self.get_lineage_for_dataset(dataset_id)
        
        # Build nodes and edges for visualization
        nodes = [{'id': dataset_id, 'name': dataset_id, 'type': 'main'}]
        edges = []
        
        for item in lineage.get('upstream', []):
            node = item['node']
            nodes.append({
                'id': node.node_id,
                'name': node.name,
                'type': node.node_type
            })
            edges.append({
                'source': node.node_id,
                'target': item['edge'].target_node,
                'type': item['edge'].transformation_type
            })
        
        for item in lineage.get('downstream', []):
            node = item['node']
            nodes.append({
                'id': node.node_id,
                'name': node.name,
                'type': node.node_type
            })
            edges.append({
                'source': item['edge'].source_node,
                'target': node.node_id,
                'type': item['edge'].transformation_type
            })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'dataset_id': dataset_id
        }
    
    def get_impact_analysis(self, dataset_id: str) -> Dict[str, Any]:
        """Analyze impact of changing a dataset."""
        lineage = self.get_lineage_for_dataset(dataset_id, direction='downstream')
        
        affected_datasets = []
        for item in lineage.get('downstream', []):
            if item['node'].dataset_id:
                affected_datasets.append(item['node'].dataset_id)
        
        return {
            'dataset_id': dataset_id,
            'direct_dependencies': len([d for d in affected_datasets if d]),
            'all_affected_datasets': list(set(affected_datasets)),
            'risk_level': 'high' if len(affected_datasets) > 5 else 'medium' if len(affected_datasets) > 2 else 'low',
            'recommendation': 'Review all downstream dependencies before making changes'
        }


class FreshnessMonitor:
    """Monitor data freshness."""
    
    def __init__(self):
        self.freshness_metrics: Dict[str, DataFreshnessMetric] = {}
        self.update_history: Dict[str, List[datetime]] = defaultdict(list)
        self.sla_definitions: Dict[str, int] = {}  # dataset_id -> SLA minutes
    
    def register_dataset(self, dataset_id: str,
                      update_frequency_minutes: int,
                      sla_minutes: int = None):
        """Register dataset for freshness monitoring."""
        self.sla_definitions[dataset_id] = sla_minutes or update_frequency_minutes * 2
    
    def record_update(self, dataset_id: str,
                     timestamp: datetime = None):
        """Record a dataset update."""
        if timestamp is None:
            timestamp = datetime.now()
        
        self.update_history[dataset_id].append(timestamp)
        
        # Keep only last 100 updates
        if len(self.update_history[dataset_id]) > 100:
            self.update_history[dataset_id] = self.update_history[dataset_id][-100:]
        
        # Update freshness metric
        self._calculate_freshness(dataset_id)
    
    def _calculate_freshness(self, dataset_id: str):
        """Calculate current freshness status."""
        updates = self.update_history.get(dataset_id, [])
        
        if not updates:
            metric = DataFreshnessMetric(
                dataset_id=dataset_id,
                last_updated=None,
                update_frequency_minutes=self.sla_definitions.get(dataset_id, 60),
                expected_update_time=None,
                status=DataFreshnessStatus.UNKNOWN,
                delay_minutes=0,
                severity='info'
            )
        else:
            last_update = max(updates)
            frequency = self.sla_definitions.get(dataset_id, 60)
            
            # Calculate expected next update
            if len(updates) >= 2:
                intervals = [
                    (updates[i] - updates[i-1]).total_seconds() / 60
                    for i in range(1, len(updates))
                ]
                avg_interval = np.mean(intervals)
                frequency = int(avg_interval)
            
            expected_update = last_update + timedelta(minutes=frequency)
            delay = (datetime.now() - expected_update).total_seconds() / 60
            
            # Determine status
            if delay < 0:
                status = DataFreshnessStatus.FRESH
                severity = 'info'
            elif delay < frequency * 0.5:
                status = DataFreshnessStatus.STALE
                severity = 'warning'
            else:
                status = DataFreshnessStatus.CRITICAL
                severity = 'critical'
            
            metric = DataFreshnessMetric(
                dataset_id=dataset_id,
                last_updated=last_update,
                update_frequency_minutes=frequency,
                expected_update_time=expected_update,
                status=status,
                delay_minutes=max(delay, 0),
                severity=severity
            )
        
        self.freshness_metrics[dataset_id] = metric
    
    def get_freshness_dashboard(self) -> Dict[str, Any]:
        """Get freshness monitoring dashboard."""
        # Update all metrics
        for dataset_id in self.update_history.keys():
            self._calculate_freshness(dataset_id)
        
        statuses = defaultdict(list)
        for metric in self.freshness_metrics.values():
            statuses[metric.status.value].append(metric.dataset_id)
        
        stale_datasets = [
            {
                'dataset_id': m.dataset_id,
                'last_updated': m.last_updated,
                'delay_minutes': m.delay_minutes,
                'severity': m.severity
            }
            for m in self.freshness_metrics.values()
            if m.status in [DataFreshnessStatus.STALE, DataFreshnessStatus.CRITICAL]
        ]
        
        return {
            'total_monitored': len(self.freshness_metrics),
            'fresh_count': len(statuses.get('fresh', [])),
            'stale_count': len(statuses.get('stale', [])),
            'critical_count': len(statuses.get('critical', [])),
            'unknown_count': len(statuses.get('unknown', [])),
            'stale_datasets': sorted(stale_datasets, key=lambda x: x['delay_minutes'], reverse=True)[:10],
            'last_updated': datetime.now()
        }
    
    def get_dataset_freshness(self, dataset_id: str) -> Optional[DataFreshnessMetric]:
        """Get freshness for specific dataset."""
        self._calculate_freshness(dataset_id)
        return self.freshness_metrics.get(dataset_id)


# Global instances
pipeline_monitor = PipelineMonitor()
lineage_tracker = LineageTracker()
freshness_monitor = FreshnessMonitor()


# Convenience functions
def monitor_pipeline_run(pipeline_id: str,
                         name: str,
                         source_datasets: List[str],
                         target_dataset: str) -> str:
    """Quick function to monitor pipeline."""
    pipeline_monitor.register_pipeline(pipeline_id, name, source_datasets, target_dataset)
    return pipeline_monitor.start_run(pipeline_id)


def track_data_lineage(dataset_id: str,
                      source_datasets: List[str],
                      transformation: str) -> None:
    """Quick function to track lineage."""
    lineage_tracker.register_source(dataset_id, dataset_id, 'dataset')
    if source_datasets:
        lineage_tracker.register_transformation(
            transformation, source_datasets, dataset_id, 'etl'
        )


def check_data_freshness(dataset_id: str) -> DataFreshnessMetric:
    """Quick function to check freshness."""
    return freshness_monitor.get_dataset_freshness(dataset_id)


def get_observability_dashboard() -> Dict[str, Any]:
    """Quick function to get dashboard."""
    return {
        'freshness': freshness_monitor.get_freshness_dashboard(),
        'pipelines': [
            pipeline_monitor.get_pipeline_health(pid)
            for pid in pipeline_monitor.active_pipelines.keys()
        ]
    }

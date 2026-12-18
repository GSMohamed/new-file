"""
Operations Dashboard Module
Provides ETL monitoring, job queue visualization, and performance tracking
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import threading
import time


class JobStatus(Enum):
    """ETL job status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


@dataclass
class ETLJob:
    """ETL job definition."""
    id: str
    name: str
    job_type: str  # 'extract', 'transform', 'load', 'full'
    status: JobStatus
    priority: int  # 1-10, lower is higher priority
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    dependencies: List[str] = field(default_factory=list)  # Job IDs
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PipelineExecution:
    """Pipeline execution record."""
    id: str
    pipeline_name: str
    status: JobStatus
    jobs: List[ETLJob]
    start_time: datetime
    end_time: Optional[datetime] = None
    total_duration: Optional[float] = None
    records_processed: int = 0
    error_count: int = 0


class JobQueueManager:
    """Manage ETL job queue."""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.pending_jobs: List[ETLJob] = []
        self.running_jobs: Dict[str, ETLJob] = {}
        self.completed_jobs: deque = deque(maxlen=1000)
        self.job_history: List[ETLJob] = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None
    
    def submit_job(self, name: str, job_type: str,
                  priority: int = 5,
                  dependencies: List[str] = None,
                  metadata: Dict = None) -> ETLJob:
        """Submit new job to queue."""
        job = ETLJob(
            id=f"job_{datetime.now().strftime('%Y%m%d%H%M%S')}_{name}",
            name=name,
            job_type=job_type,
            status=JobStatus.PENDING,
            priority=priority,
            created_at=datetime.now(),
            dependencies=dependencies or [],
            metadata=metadata or {}
        )
        
        with self._lock:
            self.pending_jobs.append(job)
            # Sort by priority
            self.pending_jobs.sort(key=lambda x: x.priority)
        
        return job
    
    def start(self):
        """Start job queue processor."""
        self._stop_event.clear()
        self._worker_thread = threading.Thread(target=self._process_queue, daemon=True)
        self._worker_thread.start()
    
    def stop(self):
        """Stop job queue."""
        self._stop_event.set()
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
    
    def _process_queue(self):
        """Main queue processing loop."""
        while not self._stop_event.is_set():
            with self._lock:
                # Check if we can start more jobs
                if len(self.running_jobs) >= self.max_workers:
                    time.sleep(1)
                    continue
                
                # Find next runnable job
                runnable = None
                for job in self.pending_jobs:
                    # Check dependencies
                    deps_satisfied = all(
                        d in [j.id for j in self.completed_jobs] or
                        d in [j.id for j in self.running_jobs.values()]
                        for d in job.dependencies
                    )
                    
                    if deps_satisfied:
                        runnable = job
                        break
                
                if runnable:
                    self.pending_jobs.remove(runnable)
                    self.running_jobs[runnable.id] = runnable
                    runnable.status = JobStatus.RUNNING
                    runnable.started_at = datetime.now()
                    
                    # Start job in background thread
                    thread = threading.Thread(
                        target=self._execute_job,
                        args=(runnable,),
                        daemon=True
                    )
                    thread.start()
            
            time.sleep(0.5)
    
    def _execute_job(self, job: ETLJob):
        """Execute a job."""
        try:
            # Simulate job execution
            # In production, would call actual ETL functions
            duration = np.random.uniform(1, 10)
            time.sleep(duration)
            
            # 90% success rate for simulation
            if np.random.random() < 0.9:
                job.status = JobStatus.SUCCESS
            else:
                if job.retry_count < job.max_retries:
                    job.status = JobStatus.RETRYING
                    job.retry_count += 1
                    # Re-queue
                    with self._lock:
                        self.pending_jobs.append(job)
                    return
                else:
                    job.status = JobStatus.FAILED
                    job.error_message = "Max retries exceeded"
            
        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
        
        finally:
            job.completed_at = datetime.now()
            if job.started_at:
                job.duration_seconds = (job.completed_at - job.started_at).total_seconds()
            
            with self._lock:
                del self.running_jobs[job.id]
                self.completed_jobs.append(job)
                self.job_history.append(job)
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status."""
        with self._lock:
            pending_by_type = defaultdict(int)
            for job in self.pending_jobs:
                pending_by_type[job.job_type] += 1
            
            running_by_type = defaultdict(int)
            for job in self.running_jobs.values():
                running_by_type[job.job_type] += 1
            
            return {
                'pending_count': len(self.pending_jobs),
                'running_count': len(self.running_jobs),
                'completed_count': len(self.completed_jobs),
                'pending_by_type': dict(pending_by_type),
                'running_by_type': dict(running_by_type),
                'max_workers': self.max_workers,
                'utilization': len(self.running_jobs) / self.max_workers
            }
    
    def get_job_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get job statistics."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent_jobs = [j for j in self.job_history if j.created_at > cutoff]
        
        if not recent_jobs:
            return {'message': 'No jobs in specified period'}
        
        total = len(recent_jobs)
        successful = len([j for j in recent_jobs if j.status == JobStatus.SUCCESS])
        failed = len([j for j in recent_jobs if j.status == JobStatus.FAILED])
        
        durations = [j.duration_seconds for j in recent_jobs if j.duration_seconds]
        
        return {
            'period_hours': hours,
            'total_jobs': total,
            'successful': successful,
            'failed': failed,
            'success_rate': successful / total if total > 0 else 0,
            'avg_duration': np.mean(durations) if durations else 0,
            'max_duration': max(durations) if durations else 0,
            'min_duration': min(durations) if durations else 0
        }


class OperationsDashboard:
    """Generate operations dashboard visualizations."""
    
    def __init__(self, job_queue: JobQueueManager):
        self.job_queue = job_queue
    
    def create_pipeline_status_view(self) -> Dict[str, Any]:
        """Create pipeline status overview."""
        status = self.job_queue.get_queue_status()
        stats = self.job_queue.get_job_stats(hours=24)
        
        return {
            'queue_status': status,
            'job_stats': stats,
            'health': 'healthy' if stats.get('success_rate', 0) > 0.95 else 'warning',
            'timestamp': datetime.now().isoformat()
        }
    
    def create_job_timeline(self, hours: int = 24) -> pd.DataFrame:
        """Create job execution timeline."""
        cutoff = datetime.now() - timedelta(hours=hours)
        jobs = [j for j in self.job_queue.job_history if j.created_at > cutoff]
        
        if not jobs:
            return pd.DataFrame()
        
        timeline_data = []
        for job in jobs:
            timeline_data.append({
                'job_id': job.id,
                'name': job.name,
                'type': job.job_type,
                'status': job.status.value,
                'start_time': job.started_at,
                'end_time': job.completed_at,
                'duration': job.duration_seconds,
                'priority': job.priority
            })
        
        return pd.DataFrame(timeline_data)
    
    def create_performance_metrics(self) -> Dict[str, Any]:
        """Create performance metrics."""
        # Throughput (jobs per hour)
        hour_ago = datetime.now() - timedelta(hours=1)
        recent_completed = [j for j in self.job_queue.completed_jobs 
                         if j.completed_at and j.completed_at > hour_ago]
        
        throughput = len(recent_completed)
        
        # Average wait time
        wait_times = []
        for job in self.job_queue.job_history[-100:]:
            if job.started_at and job.created_at:
                wait_time = (job.started_at - job.created_at).total_seconds()
                wait_times.append(wait_time)
        
        avg_wait = np.mean(wait_times) if wait_times else 0
        
        # Error rate
        recent = self.job_queue.job_history[-100:]
        errors = len([j for j in recent if j.status == JobStatus.FAILED])
        error_rate = errors / len(recent) if recent else 0
        
        return {
            'throughput_jobs_per_hour': throughput,
            'avg_wait_time_seconds': avg_wait,
            'error_rate': error_rate,
            'current_utilization': self.job_queue.get_queue_status()['utilization'],
            'timestamp': datetime.now().isoformat()
        }
    
    def create_resource_utilization(self) -> Dict[str, Any]:
        """Create resource utilization metrics."""
        import psutil
        
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'active_jobs': len(self.job_queue.running_jobs),
            'pending_jobs': len(self.job_queue.pending_jobs),
            'timestamp': datetime.now().isoformat()
        }


class AlertManager:
    """Manage operational alerts."""
    
    def __init__(self):
        self.alerts: List[Dict] = []
        self.alert_rules: List[Dict] = []
    
    def add_rule(self, name: str, condition: str,
                threshold: float, severity: str):
        """Add alert rule."""
        self.alert_rules.append({
            'name': name,
            'condition': condition,
            'threshold': threshold,
            'severity': severity,
            'enabled': True
        })
    
    def check_alerts(self, metrics: Dict[str, Any]) -> List[Dict]:
        """Check metrics against alert rules."""
        triggered = []
        
        for rule in self.alert_rules:
            if not rule['enabled']:
                continue
            
            # Check condition
            if rule['condition'] == 'error_rate_high':
                if metrics.get('error_rate', 0) > rule['threshold']:
                    triggered.append({
                        'rule': rule['name'],
                        'severity': rule['severity'],
                        'message': f"Error rate {metrics['error_rate']:.1%} exceeds threshold {rule['threshold']:.1%}",
                        'timestamp': datetime.now()
                    })
            
            elif rule['condition'] == 'queue_backlog':
                if metrics.get('pending_count', 0) > rule['threshold']:
                    triggered.append({
                        'rule': rule['name'],
                        'severity': rule['severity'],
                        'message': f"Queue backlog {metrics['pending_count']} exceeds threshold {rule['threshold']}",
                        'timestamp': datetime.now()
                    })
            
            elif rule['condition'] == 'job_duration':
                if metrics.get('avg_duration', 0) > rule['threshold']:
                    triggered.append({
                        'rule': rule['name'],
                        'severity': rule['severity'],
                        'message': f"Avg job duration {metrics['avg_duration']:.1f}s exceeds threshold {rule['threshold']}s",
                        'timestamp': datetime.now()
                    })
        
        self.alerts.extend(triggered)
        return triggered


# Global instance
job_queue = JobQueueManager(max_workers=4)
operations_dashboard = OperationsDashboard(job_queue)
alert_manager = AlertManager()

# Start job queue
job_queue.start()

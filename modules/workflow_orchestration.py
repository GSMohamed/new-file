"""
Workflow Orchestration Engine Module
DAG-based workflows, dependency management, and conditional logic
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict
import json
import threading
import time


class TaskStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    WAITING = "waiting"  # Waiting for dependencies
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


class WorkflowStatus(Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """Workflow task definition."""
    task_id: str
    task_name: str
    task_type: str
    config: Dict[str, Any]
    dependencies: List[str]
    upstream: List[str]  # Tasks that must complete before this one
    downstream: List[str]  # Tasks that depend on this one
    retry_count: int = 3
    retry_delay_seconds: int = 60
    timeout_seconds: int = 3600
    condition: Optional[str] = None  # Conditional execution
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class TaskExecution:
    """Task execution instance."""
    execution_id: str
    task_id: str
    workflow_run_id: str
    status: TaskStatus
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    output: Any
    error_message: Optional[str]
    retry_attempt: int = 0
    log_output: List[str] = field(default_factory=list)


@dataclass
class WorkflowRun:
    """Workflow execution instance."""
    run_id: str
    workflow_id: str
    status: WorkflowStatus
    triggered_by: str
    parameters: Dict[str, Any]
    started_at: datetime
    completed_at: Optional[datetime]
    task_executions: Dict[str, TaskExecution]
    execution_order: List[str]
    parallel_tasks: List[List[str]]


class DAGBuilder:
    """Build and validate DAG workflows."""
    
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.workflows: Dict[str, Dict] = {}
    
    def add_task(self, task_id: str,
                task_name: str,
                task_type: str,
                config: Dict[str, Any],
                dependencies: List[str] = None,
                retry_count: int = 3,
                condition: str = None) -> Task:
        """Add task to workflow."""
        task = Task(
            task_id=task_id,
            task_name=task_name,
            task_type=task_type,
            config=config,
            dependencies=dependencies or [],
            upstream=[],
            downstream=[],
            retry_count=retry_count,
            condition=condition
        )
        
        self.tasks[task_id] = task
        
        # Update dependency relationships
        for dep in task.dependencies:
            if dep in self.tasks:
                task.upstream.append(dep)
                self.tasks[dep].downstream.append(task_id)
        
        return task
    
    def validate_dag(self) -> Tuple[bool, List[str]]:
        """Validate DAG has no cycles and all dependencies exist."""
        errors = []
        
        # Check for missing dependencies
        for task_id, task in self.tasks.items():
            for dep in task.dependencies:
                if dep not in self.tasks:
                    errors.append(f"Task '{task_id}' depends on non-existent task '{dep}'")
        
        # Check for cycles using DFS
        visited = set()
        rec_stack = set()
        
        def has_cycle(node_id, path=None):
            if path is None:
                path = []
            
            visited.add(node_id)
            rec_stack.add(node_id)
            path.append(node_id)
            
            task = self.tasks.get(node_id)
            if task:
                for neighbor in task.downstream:
                    if neighbor not in visited:
                        if has_cycle(neighbor, path.copy()):
                            return True
                    elif neighbor in rec_stack:
                        cycle_start = path.index(neighbor) if neighbor in path else 0
                        cycle = path[cycle_start:] + [neighbor]
                        errors.append(f"Cycle detected: {' -> '.join(cycle)}")
                        return True
            
            rec_stack.remove(node_id)
            return False
        
        for task_id in self.tasks:
            if task_id not in visited:
                has_cycle(task_id)
        
        return len(errors) == 0, errors
    
    def get_execution_order(self) -> List[List[str]]:
        """Get parallel execution groups using topological sort."""
        # Calculate levels for each task
        levels = {}
        
        def calculate_level(task_id, visited=None):
            if visited is None:
                visited = set()
            
            if task_id in levels:
                return levels[task_id]
            
            if task_id in visited:
                return 0
            
            visited.add(task_id)
            
            task = self.tasks.get(task_id)
            if not task or not task.upstream:
                levels[task_id] = 0
                return 0
            
            max_parent_level = max(
                calculate_level(up, visited.copy()) for up in task.upstream
            )
            levels[task_id] = max_parent_level + 1
            return levels[task_id]
        
        for task_id in self.tasks:
            calculate_level(task_id)
        
        # Group by level
        max_level = max(levels.values()) if levels else 0
        parallel_groups = [[] for _ in range(max_level + 1)]
        
        for task_id, level in levels.items():
            parallel_groups[level].append(task_id)
        
        return parallel_groups
    
    def save_workflow(self, workflow_id: str,
                     name: str,
                     description: str) -> Dict[str, Any]:
        """Save workflow definition."""
        is_valid, errors = self.validate_dag()
        
        if not is_valid:
            return {'error': 'Validation failed', 'errors': errors}
        
        workflow = {
            'workflow_id': workflow_id,
            'name': name,
            'description': description,
            'tasks': {
                task_id: {
                    'task_name': task.task_name,
                    'task_type': task.task_type,
                    'config': task.config,
                    'dependencies': task.dependencies,
                    'retry_count': task.retry_count,
                    'condition': task.condition
                }
                for task_id, task in self.tasks.items()
            },
            'execution_order': self.get_execution_order(),
            'created_at': datetime.now(),
            'version': 1
        }
        
        self.workflows[workflow_id] = workflow
        
        return workflow


class WorkflowOrchestrator:
    """Execute workflows with dependency management."""
    
    def __init__(self):
        self.dag_builder = DAGBuilder()
        self.active_runs: Dict[str, WorkflowRun] = {}
        self.run_history: List[WorkflowRun] = []
        self.task_handlers: Dict[str, Callable] = {}
    
    def register_task_handler(self, task_type: str,
                             handler: Callable):
        """Register handler for task type."""
        self.task_handlers[task_type] = handler
    
    def start_workflow(self, workflow_id: str,
                      triggered_by: str = 'manual',
                      parameters: Dict = None) -> str:
        """Start workflow execution."""
        workflow = self.dag_builder.workflows.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        run_id = f"run_{workflow_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Initialize task executions
        task_executions = {}
        for task_id in workflow['tasks'].keys():
            task_exec = TaskExecution(
                execution_id=f"exec_{task_id}_{run_id}",
                task_id=task_id,
                workflow_run_id=run_id,
                status=TaskStatus.PENDING,
                started_at=None,
                completed_at=None,
                duration_seconds=None,
                output=None,
                error_message=None
            )
            task_executions[task_id] = task_exec
        
        # Create run
        run = WorkflowRun(
            run_id=run_id,
            workflow_id=workflow_id,
            status=WorkflowStatus.PENDING,
            triggered_by=triggered_by,
            parameters=parameters or {},
            started_at=datetime.now(),
            completed_at=None,
            task_executions=task_executions,
            execution_order=workflow['execution_order'],
            parallel_tasks=[]
        )
        
        self.active_runs[run_id] = run
        
        # Start execution in background
        thread = threading.Thread(target=self._execute_workflow, args=(run_id,))
        thread.start()
        
        return run_id
    
    def _execute_workflow(self, run_id: str):
        """Execute workflow."""
        run = self.active_runs[run_id]
        run.status = WorkflowStatus.RUNNING
        
        try:
            # Execute tasks in parallel groups
            for group in run.execution_order:
                # Execute tasks in this group in parallel
                threads = []
                for task_id in group:
                    t = threading.Thread(
                        target=self._execute_task,
                        args=(run_id, task_id)
                    )
                    threads.append(t)
                    t.start()
                
                # Wait for all tasks in group to complete
                for t in threads:
                    t.join()
                
                run.parallel_tasks.append(group)
            
            # All groups completed
            run.status = WorkflowStatus.SUCCESS
            run.completed_at = datetime.now()
        
        except Exception as e:
            run.status = WorkflowStatus.FAILED
            run.completed_at = datetime.now()
        
        finally:
            self.run_history.append(run)
    
    def _execute_task(self, run_id: str, task_id: str):
        """Execute a single task."""
        run = self.active_runs[run_id]
        task_exec = run.task_executions[task_id]
        workflow = self.dag_builder.workflows[run.workflow_id]
        task_def = workflow['tasks'].get(task_id)
        
        if not task_def:
            task_exec.status = TaskStatus.FAILED
            return
        
        # Check dependencies
        for dep_id in task_def.get('dependencies', []):
            dep_exec = run.task_executions.get(dep_id)
            if dep_exec and dep_exec.status != TaskStatus.SUCCESS:
                task_exec.status = TaskStatus.SKIPPED
                return
        
        # Execute task
        task_exec.status = TaskStatus.RUNNING
        task_exec.started_at = datetime.now()
        
        task_type = task_def.get('task_type')
        handler = self.task_handlers.get(task_type)
        
        if handler:
            try:
                result = handler(
                    task_id=task_id,
                    config=task_def.get('config', {}),
                    parameters=run.parameters
                )
                task_exec.status = TaskStatus.SUCCESS
                task_exec.output = result
            except Exception as e:
                task_exec.status = TaskStatus.FAILED
                task_exec.error_message = str(e)
        
        task_exec.completed_at = datetime.now()
    
    def get_run_status(self, run_id: str) -> Optional[Dict]:
        """Get workflow run status."""
        run = self.active_runs.get(run_id)
        if not run:
            run = next((r for r in self.run_history if r.run_id == run_id), None)
        
        if not run:
            return None
        
        return {
            'run_id': run_id,
            'status': run.status.value,
            'total_tasks': len(run.task_executions),
            'completed_tasks': sum(
                1 for t in run.task_executions.values()
                if t.status in [TaskStatus.SUCCESS, TaskStatus.SKIPPED, TaskStatus.FAILED]
            ),
            'started_at': run.started_at,
            'completed_at': run.completed_at
        }


# Global instance
workflow_orchestrator = WorkflowOrchestrator()


# Convenience functions
def create_workflow_dag(workflow_id: str,
                       name: str,
                       description: str) -> DAGBuilder:
    """Quick function to create workflow DAG."""
    return workflow_orchestrator.dag_builder


def run_workflow_orchestration(workflow_id: str,
                             parameters: Dict = None) -> str:
    """Quick function to run workflow."""
    return workflow_orchestrator.start_workflow(workflow_id, parameters=parameters)

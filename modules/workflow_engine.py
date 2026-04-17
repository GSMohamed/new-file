"""
Workflow Automation Module
Provides drag-and-drop pipeline builder for automated data workflows
"""
import os
import json
import uuid
import pandas as pd
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict
import threading
import time


class NodeType(Enum):
    """Types of workflow nodes."""
    # Data Sources
    DATA_UPLOAD = "data_upload"
    DATABASE_CONNECTOR = "database_connector"
    API_CONNECTOR = "api_connector"
    FILE_WATCHER = "file_watcher"
    
    # Transformations
    DATA_CLEANING = "data_cleaning"
    COLUMN_FILTER = "column_filter"
    ROW_FILTER = "row_filter"
    AGGREGATION = "aggregation"
    JOIN = "join"
    PIVOT = "pivot"
    CUSTOM_PYTHON = "custom_python"
    
    # Analytics
    ML_MODEL = "ml_model"
    FORECAST = "forecast"
    ANOMALY_DETECTION = "anomaly_detection"
    CLUSTERING = "clustering"
    
    # Outputs
    SAVE_DATASET = "save_dataset"
    EXPORT_FILE = "export_file"
    EMAIL_REPORT = "email_report"
    WEBHOOK = "webhook"
    DASHBOARD_UPDATE = "dashboard_update"


class WorkflowStatus(Enum):
    """Workflow execution status."""
    DRAFT = "draft"
    ACTIVE = "active"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class WorkflowNode:
    """Node in workflow graph."""
    id: str
    type: NodeType
    name: str
    position: Dict[str, int]  # x, y coordinates
    config: Dict[str, Any] = field(default_factory=dict)
    inputs: List[str] = field(default_factory=list)  # Node IDs
    outputs: List[str] = field(default_factory=list)  # Node IDs


@dataclass
class Workflow:
    """Complete workflow definition."""
    id: str
    name: str
    description: str
    nodes: Dict[str, WorkflowNode]
    edges: List[Dict[str, str]]  # [{"source": "node1", "target": "node2"}]
    status: WorkflowStatus
    owner: str
    created_at: datetime
    updated_at: datetime
    schedule: Optional[str] = None  # Cron expression
    last_run: Optional[datetime] = None
    run_count: int = 0
    is_template: bool = False


@dataclass
class WorkflowExecution:
    """Record of workflow execution."""
    id: str
    workflow_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    node_results: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)


class WorkflowEngine:
    """Engine for executing workflows."""
    
    def __init__(self):
        self.workflows: Dict[str, Workflow] = {}
        self.executions: Dict[str, WorkflowExecution] = {}
        self.node_handlers: Dict[NodeType, Callable] = {}
        self._register_handlers()
        self._scheduler_thread: Optional[threading.Thread] = None
        self._running = False
    
    def _register_handlers(self):
        """Register handlers for each node type."""
        self.node_handlers = {
            # Data Sources
            NodeType.DATA_UPLOAD: self._handle_data_upload,
            NodeType.DATABASE_CONNECTOR: self._handle_database_connector,
            NodeType.API_CONNECTOR: self._handle_api_connector,
            
            # Transformations
            NodeType.DATA_CLEANING: self._handle_data_cleaning,
            NodeType.COLUMN_FILTER: self._handle_column_filter,
            NodeType.ROW_FILTER: self._handle_row_filter,
            NodeType.AGGREGATION: self._handle_aggregation,
            NodeType.JOIN: self._handle_join,
            
            # Outputs
            NodeType.SAVE_DATASET: self._handle_save_dataset,
            NodeType.EXPORT_FILE: self._handle_export_file,
            NodeType.EMAIL_REPORT: self._handle_email_report,
        }
    
    def create_workflow(self, name: str, description: str = "",
                       owner: str = "system") -> Workflow:
        """Create a new workflow."""
        workflow = Workflow(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            nodes={},
            edges=[],
            status=WorkflowStatus.DRAFT,
            owner=owner,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        self.workflows[workflow.id] = workflow
        return workflow
    
    def add_node(self, workflow_id: str, node_type: NodeType,
                name: str, position: Dict[str, int],
                config: Dict[str, Any] = None) -> WorkflowNode:
        """Add a node to workflow."""
        workflow = self.workflows.get(workflow_id)
        if not workflow:
            raise ValueError("Workflow not found")
        
        node = WorkflowNode(
            id=str(uuid.uuid4()),
            type=node_type,
            name=name,
            position=position,
            config=config or {}
        )
        
        workflow.nodes[node.id] = node
        workflow.updated_at = datetime.now()
        
        return node
    
    def connect_nodes(self, workflow_id: str, source_id: str,
                     target_id: str) -> bool:
        """Connect two nodes in workflow."""
        workflow = self.workflows.get(workflow_id)
        if not workflow:
            return False
        
        if source_id not in workflow.nodes or target_id not in workflow.nodes:
            return False
        
        # Add to edges
        workflow.edges.append({
            'source': source_id,
            'target': target_id
        })
        
        # Update node references
        workflow.nodes[source_id].outputs.append(target_id)
        workflow.nodes[target_id].inputs.append(source_id)
        
        workflow.updated_at = datetime.now()
        return True
    
    def execute_workflow(self, workflow_id: str,
                        input_data: Optional[Dict] = None) -> WorkflowExecution:
        """Execute a workflow."""
        workflow = self.workflows.get(workflow_id)
        if not workflow:
            raise ValueError("Workflow not found")
        
        execution = WorkflowExecution(
            id=str(uuid.uuid4()),
            workflow_id=workflow_id,
            status='running',
            started_at=datetime.now()
        )
        
        self.executions[execution.id] = execution
        workflow.status = WorkflowStatus.RUNNING
        
        try:
            # Build execution order (topological sort)
            execution_order = self._get_execution_order(workflow)
            
            # Execute nodes in order
            context = {'input': input_data, 'data': {}}
            
            for node_id in execution_order:
                node = workflow.nodes[node_id]
                
                execution.logs.append(f"Executing node: {node.name} ({node.type.value})")
                
                # Get handler
                handler = self.node_handlers.get(node.type)
                if not handler:
                    raise ValueError(f"No handler for node type: {node.type}")
                
                # Execute
                try:
                    result = handler(node, context)
                    execution.node_results[node_id] = result
                    context['data'][node_id] = result
                    
                    execution.logs.append(f"✅ Node {node.name} completed successfully")
                    
                except Exception as e:
                    execution.errors.append(f"Node {node.name} failed: {str(e)}")
                    execution.logs.append(f"❌ Node {node.name} failed: {str(e)}")
                    raise
            
            execution.status = 'completed'
            execution.completed_at = datetime.now()
            workflow.status = WorkflowStatus.COMPLETED
            
        except Exception as e:
            execution.status = 'failed'
            execution.completed_at = datetime.now()
            workflow.status = WorkflowStatus.FAILED
            execution.errors.append(str(e))
        
        workflow.last_run = datetime.now()
        workflow.run_count += 1
        
        return execution
    
    def _get_execution_order(self, workflow: Workflow) -> List[str]:
        """Get topological execution order of nodes."""
        # Build adjacency list
        graph = defaultdict(list)
        in_degree = defaultdict(int)
        
        for edge in workflow.edges:
            source = edge['source']
            target = edge['target']
            graph[source].append(target)
            in_degree[target] += 1
            if source not in in_degree:
                in_degree[source] = 0
        
        # Kahn's algorithm
        queue = [node for node in workflow.nodes if in_degree[node] == 0]
        order = []
        
        while queue:
            node = queue.pop(0)
            order.append(node)
            
            for neighbor in graph[node]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        return order
    
    # Node Handlers
    def _handle_data_upload(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle data upload node."""
        file_path = node.config.get('file_path')
        if not file_path or not os.path.exists(file_path):
            raise ValueError(f"File not found: {file_path}")
        
        if file_path.endswith('.csv'):
            return pd.read_csv(file_path)
        elif file_path.endswith('.xlsx'):
            return pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")
    
    def _handle_database_connector(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle database connector node."""
        # Would use database module to connect and query
        query = node.config.get('query')
        connection_name = node.config.get('connection')
        
        # Mock implementation
        return pd.DataFrame({'result': ['mock_data']})
    
    def _handle_api_connector(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle API connector node."""
        import requests
        
        url = node.config.get('url')
        method = node.config.get('method', 'GET')
        
        response = requests.request(method, url)
        data = response.json()
        
        return pd.json_normalize(data)
    
    def _handle_data_cleaning(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle data cleaning node."""
        from modules.cleaner import DataCleaner
        
        # Get input data
        input_node = node.inputs[0] if node.inputs else None
        df = context['data'].get(input_node)
        
        if df is None:
            raise ValueError("No input data for cleaning")
        
        cleaner = DataCleaner()
        cleaned = cleaner.full_pipeline(
            df,
            mode=node.config.get('mode', 'standard')
        )
        
        return cleaned
    
    def _handle_column_filter(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle column filter node."""
        input_node = node.inputs[0] if node.inputs else None
        df = context['data'].get(input_node)
        
        columns = node.config.get('columns', [])
        operation = node.config.get('operation', 'include')
        
        if operation == 'include':
            return df[columns]
        else:  # exclude
            return df.drop(columns=columns)
    
    def _handle_row_filter(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle row filter node."""
        input_node = node.inputs[0] if node.inputs else None
        df = context['data'].get(input_node)
        
        condition = node.config.get('condition')
        column = node.config.get('column')
        operator = node.config.get('operator')
        value = node.config.get('value')
        
        if operator == 'eq':
            return df[df[column] == value]
        elif operator == 'gt':
            return df[df[column] > value]
        elif operator == 'lt':
            return df[df[column] < value]
        elif operator == 'contains':
            return df[df[column].astype(str).str.contains(value)]
        
        return df
    
    def _handle_aggregation(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle aggregation node."""
        input_node = node.inputs[0] if node.inputs else None
        df = context['data'].get(input_node)
        
        group_by = node.config.get('group_by', [])
        aggregations = node.config.get('aggregations', {})
        
        return df.groupby(group_by).agg(aggregations).reset_index()
    
    def _handle_join(self, node: WorkflowNode, context: Dict) -> pd.DataFrame:
        """Handle join node."""
        if len(node.inputs) < 2:
            raise ValueError("Join requires at least 2 inputs")
        
        left_df = context['data'].get(node.inputs[0])
        right_df = context['data'].get(node.inputs[1])
        
        on = node.config.get('on')
        how = node.config.get('how', 'inner')
        
        return pd.merge(left_df, right_df, on=on, how=how)
    
    def _handle_save_dataset(self, node: WorkflowNode, context: Dict) -> str:
        """Handle save dataset node."""
        input_node = node.inputs[0] if node.inputs else None
        df = context['data'].get(input_node)
        
        dataset_name = node.config.get('dataset_name', 'untitled')
        
        # Would save to storage
        return f"Dataset saved: {dataset_name}"
    
    def _handle_export_file(self, node: WorkflowNode, context: Dict) -> str:
        """Handle export file node."""
        input_node = node.inputs[0] if node.inputs else None
        df = context['data'].get(input_node)
        
        file_path = node.config.get('file_path', 'export.csv')
        format = node.config.get('format', 'csv')
        
        if format == 'csv':
            df.to_csv(file_path, index=False)
        elif format == 'excel':
            df.to_excel(file_path, index=False)
        elif format == 'json':
            df.to_json(file_path, orient='records')
        
        return f"Exported to: {file_path}"
    
    def _handle_email_report(self, node: WorkflowNode, context: Dict) -> str:
        """Handle email report node."""
        recipients = node.config.get('recipients', [])
        subject = node.config.get('subject', 'Report')
        
        # Would integrate with email service
        return f"Email sent to: {', '.join(recipients)}"
    
    def schedule_workflow(self, workflow_id: str, cron_expression: str):
        """Schedule workflow with cron expression."""
        workflow = self.workflows.get(workflow_id)
        if not workflow:
            return False
        
        workflow.schedule = cron_expression
        workflow.status = WorkflowStatus.ACTIVE
        
        # Start scheduler if not running
        if not self._running:
            self._start_scheduler()
        
        return True
    
    def _start_scheduler(self):
        """Start the workflow scheduler."""
        self._running = True
        self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._scheduler_thread.start()
    
    def _scheduler_loop(self):
        """Main scheduler loop."""
        while self._running:
            now = datetime.now()
            
            for workflow in self.workflows.values():
                if workflow.schedule and workflow.status == WorkflowStatus.ACTIVE:
                    # Check if should run
                    if self._should_run(workflow, now):
                        try:
                            self.execute_workflow(workflow.id)
                        except Exception as e:
                            print(f"Scheduled workflow failed: {e}")
            
            time.sleep(60)  # Check every minute
    
    def _should_run(self, workflow: Workflow, now: datetime) -> bool:
        """Check if workflow should run based on schedule."""
        if not workflow.last_run:
            return True
        
        # Simple interval-based check (would use cron parsing in production)
        interval_minutes = 60  # Default hourly
        
        elapsed = (now - workflow.last_run).total_seconds() / 60
        return elapsed >= interval_minutes


class WorkflowBuilder:
    """Helper class for building workflows programmatically."""
    
    def __init__(self, engine: WorkflowEngine):
        self.engine = engine
        self.workflow: Optional[Workflow] = None
    
    def create(self, name: str, description: str = "") -> 'WorkflowBuilder':
        """Create new workflow."""
        self.workflow = self.engine.create_workflow(name, description)
        return self
    
    def add_source(self, source_type: str, name: str,
                  config: Dict[str, Any], position: Dict[str, int] = None) -> str:
        """Add data source node."""
        pos = position or {'x': 100, 'y': 100}
        
        node_type_map = {
            'upload': NodeType.DATA_UPLOAD,
            'database': NodeType.DATABASE_CONNECTOR,
            'api': NodeType.API_CONNECTOR
        }
        
        node_type = node_type_map.get(source_type, NodeType.DATA_UPLOAD)
        node = self.engine.add_node(self.workflow.id, node_type, name, pos, config)
        return node.id
    
    def add_transform(self, transform_type: str, name: str,
                     config: Dict[str, Any], 
                     inputs: List[str],
                     position: Dict[str, int] = None) -> str:
        """Add transformation node."""
        pos = position or {'x': 300, 'y': 100}
        
        node_type_map = {
            'clean': NodeType.DATA_CLEANING,
            'filter_columns': NodeType.COLUMN_FILTER,
            'filter_rows': NodeType.ROW_FILTER,
            'aggregate': NodeType.AGGREGATION,
            'join': NodeType.JOIN
        }
        
        node_type = node_type_map.get(transform_type, NodeType.DATA_CLEANING)
        node = self.engine.add_node(self.workflow.id, node_type, name, pos, config)
        
        # Connect to inputs
        for input_id in inputs:
            self.engine.connect_nodes(self.workflow.id, input_id, node.id)
        
        return node.id
    
    def add_output(self, output_type: str, name: str,
                  config: Dict[str, Any],
                  inputs: List[str],
                  position: Dict[str, int] = None) -> str:
        """Add output node."""
        pos = position or {'x': 500, 'y': 100}
        
        node_type_map = {
            'save': NodeType.SAVE_DATASET,
            'export': NodeType.EXPORT_FILE,
            'email': NodeType.EMAIL_REPORT
        }
        
        node_type = node_type_map.get(output_type, NodeType.SAVE_DATASET)
        node = self.engine.add_node(self.workflow.id, node_type, name, pos, config)
        
        # Connect to inputs
        for input_id in inputs:
            self.engine.connect_nodes(self.workflow.id, input_id, node.id)
        
        return node.id
    
    def build(self) -> Workflow:
        """Return built workflow."""
        return self.workflow


class WorkflowTemplates:
    """Pre-built workflow templates."""
    
    @staticmethod
    def create_etl_template(engine: WorkflowEngine, owner: str = "system") -> Workflow:
        """Create ETL workflow template."""
        builder = WorkflowBuilder(engine)
        builder.create("ETL Pipeline", "Extract, Transform, Load workflow")
        
        # Source
        source_id = builder.add_source('upload', 'Data Source', {
            'file_path': '/path/to/input.csv'
        }, {'x': 100, 'y': 100})
        
        # Transform
        clean_id = builder.add_transform('clean', 'Clean Data', {
            'mode': 'standard'
        }, [source_id], {'x': 300, 'y': 100})
        
        # Output
        output_id = builder.add_output('save', 'Save to Warehouse', {
            'dataset_name': 'cleaned_data'
        }, [clean_id], {'x': 500, 'y': 100})
        
        workflow = builder.build()
        workflow.is_template = True
        
        return workflow
    
    @staticmethod
    def create_reporting_template(engine: WorkflowEngine, owner: str = "system") -> Workflow:
        """Create automated reporting workflow template."""
        builder = WorkflowBuilder(engine)
        builder.create("Daily Report", "Automated daily reporting")
        
        # Database source
        source_id = builder.add_source('database', 'Query Database', {
            'connection': 'analytics_db',
            'query': 'SELECT * FROM sales WHERE date >= CURRENT_DATE - 1'
        }, {'x': 100, 'y': 100})
        
        # Aggregate
        agg_id = builder.add_transform('aggregate', 'Summarize', {
            'group_by': ['region'],
            'aggregations': {'revenue': 'sum'}
        }, [source_id], {'x': 300, 'y': 100})
        
        # Email report
        email_id = builder.add_output('email', 'Send Report', {
            'recipients': ['manager@company.com'],
            'subject': 'Daily Sales Report'
        }, [agg_id], {'x': 500, 'y': 100})
        
        workflow = builder.build()
        workflow.is_template = True
        
        return workflow


# Global instance
workflow_engine = WorkflowEngine()

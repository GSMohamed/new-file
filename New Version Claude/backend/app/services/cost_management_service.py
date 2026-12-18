"""
Cost Management & Optimization Module
Resource usage tracking, query cost estimation, and cost attribution
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict
import hashlib


class ResourceType(Enum):
    """Types of resources."""
    COMPUTE = "compute"
    STORAGE = "storage"
    NETWORK = "network"
    MEMORY = "memory"


class OperationType(Enum):
    """Types of operations."""
    QUERY = "query"
    TRANSFORMATION = "transformation"
    ML_TRAINING = "ml_training"
    EXPORT = "export"
    IMPORT = "import"
    CACHE = "cache"


@dataclass
class ResourceUsage:
    """Resource usage record."""
    usage_id: str
    operation_type: OperationType
    resource_type: ResourceType
    user_id: str
    team_id: str
    dataset_id: Optional[str]
    quantity: float
    unit: str
    cost_per_unit: float
    start_time: datetime
    end_time: Optional[datetime]
    metadata: Dict[str, Any]


@dataclass
class QueryCost:
    """Query cost estimation."""
    query_id: str
    estimated_cost: float
    actual_cost: Optional[float]
    confidence: float
    factors: Dict[str, float]
    optimization_suggestions: List[str]


@dataclass
class CostAllocation:
    """Cost attribution to teams/users."""
    allocation_id: str
    entity_type: str  # 'user', 'team', 'dataset', 'project'
    entity_id: str
    period_start: datetime
    period_end: datetime
    total_cost: float
    breakdown: Dict[str, float]
    usage_summary: Dict[str, Any]


@dataclass
class AutoScalingConfig:
    """Auto-scaling configuration."""
    config_id: str
    resource_type: ResourceType
    min_capacity: float
    max_capacity: float
    target_utilization: float
    scale_up_threshold: float
    scale_down_threshold: float
    current_capacity: float
    last_scaled: datetime


class ResourceTracker:
    """Track resource usage across operations."""
    
    def __init__(self):
        self.usage_records: List[ResourceUsage] = []
        self.pricing: Dict[str, float] = {
            'compute_cpu_hour': 0.05,
            'compute_memory_gb_hour': 0.01,
            'storage_gb_month': 0.02,
            'network_egress_gb': 0.09,
            'query_per_1m_rows': 0.001
        }
        self.active_operations: Dict[str, ResourceUsage] = {}
    
    def start_tracking(self, operation_type: OperationType,
                      resource_type: ResourceType,
                      user_id: str,
                      team_id: str,
                      dataset_id: str = None,
                      estimated_quantity: float = 0,
                      unit: str = 'units',
                      metadata: Dict = None) -> str:
        """Start tracking resource usage."""
        usage_id = f"usage_{datetime.now().strftime('%Y%m%d%H%M%S')}_{hashlib.md5(user_id.encode()).hexdigest()[:8]}"
        
        usage = ResourceUsage(
            usage_id=usage_id,
            operation_type=operation_type,
            resource_type=resource_type,
            user_id=user_id,
            team_id=team_id,
            dataset_id=dataset_id,
            quantity=estimated_quantity,
            unit=unit,
            cost_per_unit=self.pricing.get(f"{resource_type.value}_{unit}", 0.01),
            start_time=datetime.now(),
            end_time=None,
            metadata=metadata or {}
        )
        
        self.active_operations[usage_id] = usage
        
        return usage_id
    
    def end_tracking(self, usage_id: str,
                    actual_quantity: float,
                    metadata_updates: Dict = None):
        """End tracking and calculate cost."""
        usage = self.active_operations.get(usage_id)
        if not usage:
            return None
        
        usage.end_time = datetime.now()
        usage.quantity = actual_quantity
        
        if metadata_updates:
            usage.metadata.update(metadata_updates)
        
        # Calculate cost
        cost = usage.quantity * usage.cost_per_unit
        usage.metadata['calculated_cost'] = cost
        
        self.usage_records.append(usage)
        del self.active_operations[usage_id]
        
        return cost
    
    def get_usage_summary(self, start_date: datetime,
                         end_date: datetime,
                         group_by: str = 'user') -> Dict[str, Any]:
        """Get resource usage summary."""
        filtered = [
            u for u in self.usage_records
            if start_date <= u.start_time <= end_date
        ]
        
        if not filtered:
            return {'message': 'No usage data in period'}
        
        summary = defaultdict(lambda: {'quantity': 0, 'cost': 0, 'operations': 0})
        
        for usage in filtered:
            key = getattr(usage, group_by, 'unknown')
            summary[key]['quantity'] += usage.quantity
            summary[key]['cost'] += usage.metadata.get('calculated_cost', 0)
            summary[key]['operations'] += 1
        
        return {
            'period': f"{start_date} to {end_date}",
            'total_operations': len(filtered),
            'total_cost': sum(u.metadata.get('calculated_cost', 0) for u in filtered),
            'by_' + group_by: dict(summary),
            'by_resource_type': self._summarize_by_resource_type(filtered)
        }
    
    def _summarize_by_resource_type(self, usages: List[ResourceUsage]) -> Dict:
        """Summarize usage by resource type."""
        by_type = defaultdict(lambda: {'quantity': 0, 'cost': 0})
        
        for usage in usages:
            rt = usage.resource_type.value
            by_type[rt]['quantity'] += usage.quantity
            by_type[rt]['cost'] += usage.metadata.get('calculated_cost', 0)
        
        return dict(by_type)


class CostEstimator:
    """Estimate costs for operations."""
    
    def __init__(self):
        self.cost_factors = {
            'query': {
                'base_cost': 0.01,
                'per_row': 0.000001,
                'per_column': 0.0001,
                'per_join': 0.05,
                'per_aggregate': 0.02
            },
            'transformation': {
                'base_cost': 0.10,
                'per_row': 0.00001,
                'per_column': 0.001,
                'complexity_multiplier': {
                    'simple': 1.0,
                    'medium': 2.0,
                    'complex': 5.0
                }
            },
            'ml_training': {
                'base_cost': 1.00,
                'per_iteration': 0.10,
                'per_feature': 0.05,
                'per_row': 0.0001
            }
        }
        self.estimation_history: List[QueryCost] = []
    
    def estimate_query_cost(self, df: pd.DataFrame,
                           query_type: str = 'select',
                           joins: int = 0,
                           aggregates: int = 0,
                           where_clauses: int = 0) -> QueryCost:
        """Estimate cost of a query."""
        factors = self.cost_factors['query']
        
        rows = len(df)
        cols = len(df.columns)
        
        # Calculate components
        base = factors['base_cost']
        row_cost = rows * factors['per_row']
        col_cost = cols * factors['per_column']
        join_cost = joins * factors['per_join']
        agg_cost = aggregates * factors['per_aggregate']
        
        total = base + row_cost + col_cost + join_cost + agg_cost
        
        # Confidence based on data known
        confidence = 0.9 if rows > 0 else 0.5
        
        # Optimization suggestions
        suggestions = []
        if rows > 1000000:
            suggestions.append("Consider adding filters to reduce row count")
        if joins > 2:
            suggestions.append("Multiple joins detected - verify indexes are in place")
        if cols > 50:
            suggestions.append("Querying many columns - select only needed columns")
        if aggregates > 5:
            suggestions.append("Many aggregations - consider pre-aggregated tables")
        
        query_id = f"query_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        cost_estimate = QueryCost(
            query_id=query_id,
            estimated_cost=total,
            actual_cost=None,
            confidence=confidence,
            factors={
                'base': base,
                'rows': row_cost,
                'columns': col_cost,
                'joins': join_cost,
                'aggregates': agg_cost
            },
            optimization_suggestions=suggestions
        )
        
        self.estimation_history.append(cost_estimate)
        
        return cost_estimate
    
    def estimate_transformation_cost(self,
                                    input_rows: int,
                                    input_cols: int,
                                    complexity: str = 'medium') -> float:
        """Estimate data transformation cost."""
        factors = self.cost_factors['transformation']
        
        base = factors['base_cost']
        row_cost = input_rows * factors['per_row']
        col_cost = input_cols * factors['per_column']
        complexity_mult = factors['complexity_multiplier'].get(complexity, 1.0)
        
        return (base + row_cost + col_cost) * complexity_mult
    
    def estimate_ml_training_cost(self,
                                 n_rows: int,
                                 n_features: int,
                                 n_iterations: int = 100) -> float:
        """Estimate ML training cost."""
        factors = self.cost_factors['ml_training']
        
        base = factors['base_cost']
        iter_cost = n_iterations * factors['per_iteration']
        feat_cost = n_features * factors['per_feature']
        row_cost = n_rows * factors['per_row']
        
        return base + iter_cost + feat_cost + row_cost
    
    def record_actual_cost(self, query_id: str,
                          actual_cost: float):
        """Record actual cost for accuracy tracking."""
        for estimate in self.estimation_history:
            if estimate.query_id == query_id:
                estimate.actual_cost = actual_cost
                break
    
    def get_estimation_accuracy(self) -> Dict[str, float]:
        """Calculate estimation accuracy."""
        completed = [
            e for e in self.estimation_history
            if e.actual_cost is not None
        ]
        
        if not completed:
            return {'message': 'No completed estimations'}
        
        errors = [
            abs(e.estimated_cost - e.actual_cost) / e.actual_cost
            for e in completed
        ]
        
        return {
            'total_estimations': len(self.estimation_history),
            'completed_estimations': len(completed),
            'mean_absolute_percentage_error': np.mean(errors),
            'within_10_percent': sum(1 for e in errors if e < 0.1) / len(errors),
            'within_25_percent': sum(1 for e in errors if e < 0.25) / len(errors)
        }


class CostAttribution:
    """Attribute costs to teams, users, and projects."""
    
    def __init__(self):
        self.allocations: List[CostAllocation] = []
        self.team_budgets: Dict[str, float] = {}
        self.user_limits: Dict[str, float] = {}
        self.alert_thresholds: Dict[str, float] = {}
    
    def set_team_budget(self, team_id: str,
                       monthly_budget: float,
                       alert_threshold: float = 0.8):
        """Set budget for a team."""
        self.team_budgets[team_id] = monthly_budget
        self.alert_thresholds[team_id] = alert_threshold
    
    def allocate_costs(self, start_date: datetime,
                      end_date: datetime,
                      usage_records: List[ResourceUsage]) -> List[CostAllocation]:
        """Allocate costs to entities."""
        allocations = []
        
        # Group by team
        by_team = defaultdict(list)
        by_user = defaultdict(list)
        by_dataset = defaultdict(list)
        
        for usage in usage_records:
            if start_date <= usage.start_time <= end_date:
                by_team[usage.team_id].append(usage)
                by_user[usage.user_id].append(usage)
                if usage.dataset_id:
                    by_dataset[usage.dataset_id].append(usage)
        
        # Create allocations
        for team_id, usages in by_team.items():
            total_cost = sum(u.metadata.get('calculated_cost', 0) for u in usages)
            
            allocation = CostAllocation(
                allocation_id=f"alloc_team_{team_id}_{start_date.strftime('%Y%m')}",
                entity_type='team',
                entity_id=team_id,
                period_start=start_date,
                period_end=end_date,
                total_cost=total_cost,
                breakdown=self._calculate_breakdown(usages),
                usage_summary={
                    'total_operations': len(usages),
                    'by_operation_type': self._group_by_operation_type(usages)
                }
            )
            
            allocations.append(allocation)
        
        self.allocations.extend(allocations)
        
        return allocations
    
    def _calculate_breakdown(self, usages: List[ResourceUsage]) -> Dict[str, float]:
        """Calculate cost breakdown by resource type."""
        breakdown = defaultdict(float)
        
        for usage in usages:
            cost = usage.metadata.get('calculated_cost', 0)
            breakdown[usage.resource_type.value] += cost
            breakdown[usage.operation_type.value] += cost
        
        return dict(breakdown)
    
    def _group_by_operation_type(self, usages: List[ResourceUsage]) -> Dict[str, int]:
        """Group usages by operation type."""
        counts = defaultdict(int)
        for usage in usages:
            counts[usage.operation_type.value] += 1
        return dict(counts)
    
    def check_budget_alerts(self, team_id: str,
                           current_cost: float) -> Optional[Dict]:
        """Check if team is approaching or exceeding budget."""
        budget = self.team_budgets.get(team_id)
        if not budget:
            return None
        
        threshold = self.alert_thresholds.get(team_id, 0.8)
        utilization = current_cost / budget
        
        if utilization >= 1.0:
            return {
                'team_id': team_id,
                'alert_type': 'budget_exceeded',
                'severity': 'critical',
                'message': f'Budget exceeded: ${current_cost:.2f} / ${budget:.2f}',
                'utilization': utilization
            }
        elif utilization >= threshold:
            return {
                'team_id': team_id,
                'alert_type': 'budget_warning',
                'severity': 'warning',
                'message': f'Budget warning: ${current_cost:.2f} / ${budget:.2f} ({utilization:.1%})',
                'utilization': utilization
            }
        
        return None
    
    def get_cost_report(self, entity_type: str = 'team',
                       period_months: int = 1) -> Dict[str, Any]:
        """Generate cost attribution report."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30 * period_months)
        
        relevant = [
            a for a in self.allocations
            if a.entity_type == entity_type and a.period_start >= start_date
        ]
        
        if not relevant:
            return {'message': f'No {entity_type} allocations found'}
        
        by_entity = defaultdict(lambda: {'total': 0, 'allocations': []})
        
        for allocation in relevant:
            by_entity[allocation.entity_id]['total'] += allocation.total_cost
            by_entity[allocation.entity_id]['allocations'].append(allocation)
        
        # Sort by total cost
        sorted_entities = sorted(
            by_entity.items(),
            key=lambda x: x[1]['total'],
            reverse=True
        )
        
        return {
            'period': f"{start_date.date()} to {end_date.date()}",
            'total_cost': sum(a.total_cost for a in relevant),
            'entity_type': entity_type,
            'top_consumers': [
                {
                    'entity_id': entity_id,
                    'total_cost': data['total'],
                    'allocation_count': len(data['allocations'])
                }
                for entity_id, data in sorted_entities[:10]
            ]
        }


class AutoScalingManager:
    """Manage auto-scaling of resources."""
    
    def __init__(self):
        self.configs: Dict[str, AutoScalingConfig] = {}
        self.scaling_history: List[Dict] = []
        self.utilization_metrics: Dict[str, List[float]] = defaultdict(list)
    
    def configure_scaling(self, resource_type: ResourceType,
                         config_id: str,
                         min_capacity: float,
                         max_capacity: float,
                         target_utilization: float = 0.7) -> AutoScalingConfig:
        """Configure auto-scaling."""
        config = AutoScalingConfig(
            config_id=config_id,
            resource_type=resource_type,
            min_capacity=min_capacity,
            max_capacity=max_capacity,
            target_utilization=target_utilization,
            scale_up_threshold=target_utilization + 0.1,
            scale_down_threshold=target_utilization - 0.2,
            current_capacity=min_capacity,
            last_scaled=datetime.now()
        )
        
        self.configs[config_id] = config
        
        return config
    
    def record_utilization(self, config_id: str,
                          utilization: float):
        """Record current utilization."""
        self.utilization_metrics[config_id].append(utilization)
        
        # Keep only last 20 measurements
        if len(self.utilization_metrics[config_id]) > 20:
            self.utilization_metrics[config_id] = self.utilization_metrics[config_id][-20:]
        
        # Check if scaling needed
        self._evaluate_scaling(config_id)
    
    def _evaluate_scaling(self, config_id: str):
        """Evaluate if scaling is needed."""
        config = self.configs.get(config_id)
        if not config:
            return
        
        metrics = self.utilization_metrics.get(config_id, [])
        if len(metrics) < 5:
            return
        
        # Use average of last 5 measurements
        recent_avg = np.mean(metrics[-5:])
        
        if recent_avg > config.scale_up_threshold and config.current_capacity < config.max_capacity:
            # Scale up
            new_capacity = min(config.current_capacity * 1.5, config.max_capacity)
            self._apply_scaling(config_id, new_capacity, 'up')
        
        elif recent_avg < config.scale_down_threshold and config.current_capacity > config.min_capacity:
            # Scale down
            new_capacity = max(config.current_capacity * 0.75, config.min_capacity)
            self._apply_scaling(config_id, new_capacity, 'down')
    
    def _apply_scaling(self, config_id: str,
                      new_capacity: float,
                      direction: str):
        """Apply scaling decision."""
        config = self.configs[config_id]
        
        old_capacity = config.current_capacity
        config.current_capacity = new_capacity
        config.last_scaled = datetime.now()
        
        self.scaling_history.append({
            'config_id': config_id,
            'direction': direction,
            'old_capacity': old_capacity,
            'new_capacity': new_capacity,
            'timestamp': datetime.now(),
            'trigger_utilization': np.mean(self.utilization_metrics[config_id][-5:])
        })
    
    def get_scaling_recommendations(self) -> List[Dict]:
        """Get scaling recommendations."""
        recommendations = []
        
        for config_id, config in self.configs.items():
            metrics = self.utilization_metrics.get(config_id, [])
            
            if len(metrics) >= 10:
                trend = np.polyfit(range(len(metrics)), metrics, 1)[0]
                
                if trend > 0.01 and config.current_capacity < config.max_capacity:
                    recommendations.append({
                        'config_id': config_id,
                        'action': 'scale_up',
                        'reason': f'Utilization trending up: {trend:.3f}/measurement',
                        'current_capacity': config.current_capacity,
                        'recommended_capacity': min(config.current_capacity * 1.3, config.max_capacity)
                    })
                
                elif trend < -0.01 and config.current_capacity > config.min_capacity:
                    recommendations.append({
                        'config_id': config_id,
                        'action': 'scale_down',
                        'reason': f'Utilization trending down: {trend:.3f}/measurement',
                        'current_capacity': config.current_capacity,
                        'recommended_capacity': max(config.current_capacity * 0.8, config.min_capacity)
                    })
        
        return recommendations


# Global instances
resource_tracker = ResourceTracker()
cost_estimator = CostEstimator()
cost_attribution = CostAttribution()
auto_scaling = AutoScalingManager()


# Convenience functions
def estimate_query_cost(df: pd.DataFrame,
                       joins: int = 0,
                       aggregates: int = 0) -> QueryCost:
    """Quick function to estimate query cost."""
    return cost_estimator.estimate_query_cost(df, joins=joins, aggregates=aggregates)


def track_resource_usage(user_id: str,
                        team_id: str,
                        operation_type: str,
                        quantity: float) -> str:
    """Quick function to track resource usage."""
    op_type = OperationType(operation_type) if operation_type in [e.value for e in OperationType] else OperationType.QUERY
    return resource_tracker.start_tracking(
        op_type, ResourceType.COMPUTE, user_id, team_id, estimated_quantity=quantity
    )


def get_team_cost_report(team_id: str) -> Dict:
    """Quick function to get team cost report."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    records = [u for u in resource_tracker.usage_records if u.team_id == team_id]
    return cost_attribution.allocate_costs(start_date, end_date, records)

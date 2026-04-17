"""
Performance Learning Module
Query optimization, cache strategy optimization, and resource allocation learning
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
import time
import hashlib


@dataclass
class QueryPattern:
    """Learned query pattern."""
    pattern_id: str
    query_signature: str
    table_columns: List[str]
    filter_columns: List[str]
    avg_execution_time: float
    execution_count: int
    optimal_indexes: List[str]
    last_executed: datetime
    performance_trend: List[float]


@dataclass
class CacheStrategy:
    """Cache strategy configuration."""
    strategy_id: str
    dataset_id: str
    cache_type: str  # 'full', 'partial', 'aggregated', 'none'
    ttl_seconds: int
    invalidation_triggers: List[str]
    hit_rate: float
    memory_usage_mb: float
    last_optimized: datetime


@dataclass
class ResourceAllocation:
    """Resource allocation configuration."""
    allocation_id: str
    operation_type: str
    cpu_cores: int
    memory_gb: float
    priority: int
    estimated_duration: float
    actual_duration: Optional[float]
    efficiency_score: float


class QueryOptimizer:
    """Learn and optimize query patterns."""
    
    def __init__(self):
        self.query_patterns: Dict[str, QueryPattern] = {}
        self.execution_history: List[Dict] = []
        self.suggested_indexes: Dict[str, List[str]] = defaultdict(list)
        self.optimization_rules: List[Dict] = []
    
    def record_query(self, query_signature: str,
                    table_columns: List[str],
                    filter_columns: List[str],
                    execution_time: float):
        """Record query execution for learning."""
        # Create query signature hash
        pattern_id = hashlib.md5(query_signature.encode()).hexdigest()[:12]
        
        if pattern_id in self.query_patterns:
            pattern = self.query_patterns[pattern_id]
            pattern.execution_count += 1
            pattern.avg_execution_time = (
                (pattern.avg_execution_time * (pattern.execution_count - 1) + execution_time)
                / pattern.execution_count
            )
            pattern.performance_trend.append(execution_time)
            pattern.last_executed = datetime.now()
            
            # Keep only last 100 executions
            if len(pattern.performance_trend) > 100:
                pattern.performance_trend = pattern.performance_trend[-100:]
        else:
            self.query_patterns[pattern_id] = QueryPattern(
                pattern_id=pattern_id,
                query_signature=query_signature,
                table_columns=table_columns,
                filter_columns=filter_columns,
                avg_execution_time=execution_time,
                execution_count=1,
                optimal_indexes=[],
                last_executed=datetime.now(),
                performance_trend=[execution_time]
            )
        
        # Analyze for optimization opportunities
        self._analyze_for_optimization(pattern_id)
    
    def _analyze_for_optimization(self, pattern_id: str):
        """Analyze query pattern for optimization opportunities."""
        pattern = self.query_patterns[pattern_id]
        
        # Suggest indexes for frequently filtered columns
        if pattern.execution_count > 5 and pattern.filter_columns:
            for col in pattern.filter_columns:
                if col not in self.suggested_indexes[pattern_id]:
                    self.suggested_indexes[pattern_id].append(col)
        
        # Detect performance degradation
        if len(pattern.performance_trend) >= 10:
            recent_avg = np.mean(pattern.performance_trend[-10:])
            older_avg = np.mean(pattern.performance_trend[-20:-10])
            
            if recent_avg > older_avg * 1.2:  # 20% slower
                self.optimization_rules.append({
                    'pattern_id': pattern_id,
                    'issue': 'performance_degradation',
                    'recommendation': 'Consider query restructuring or adding indexes',
                    'detected_at': datetime.now()
                })
    
    def get_optimization_suggestions(self, pattern_id: str) -> List[str]:
        """Get optimization suggestions for a query pattern."""
        pattern = self.query_patterns.get(pattern_id)
        if not pattern:
            return []
        
        suggestions = []
        
        # Index suggestions
        indexes = self.suggested_indexes.get(pattern_id, [])
        if indexes:
            suggestions.append(f"Consider adding index on columns: {', '.join(indexes)}")
        
        # Caching suggestions
        if pattern.execution_count > 10 and pattern.avg_execution_time > 1.0:
            suggestions.append("Query executed frequently with high latency - consider caching results")
        
        # Column pruning
        if len(pattern.table_columns) > 10:
            suggestions.append(f"Query selects {len(pattern.table_columns)} columns - consider selecting only needed columns")
        
        return suggestions
    
    def predict_execution_time(self, query_signature: str,
                              table_columns: List[str],
                              filter_columns: List[str]) -> Optional[float]:
        """Predict execution time based on learned patterns."""
        # Find similar patterns
        similar_patterns = [
            p for p in self.query_patterns.values()
            if len(set(p.table_columns) & set(table_columns)) / max(len(p.table_columns), len(table_columns)) > 0.5
        ]
        
        if similar_patterns:
            # Average of similar patterns
            avg_time = np.mean([p.avg_execution_time for p in similar_patterns])
            return avg_time
        
        return None
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get query performance report."""
        if not self.query_patterns:
            return {'message': 'No query data available'}
        
        all_times = [p.avg_execution_time for p in self.query_patterns.values()]
        
        return {
            'total_patterns_learned': len(self.query_patterns),
            'total_executions': sum(p.execution_count for p in self.query_patterns.values()),
            'avg_execution_time': np.mean(all_times),
            'slowest_queries': sorted(
                self.query_patterns.values(),
                key=lambda x: x.avg_execution_time,
                reverse=True
            )[:5],
            'most_frequent_queries': sorted(
                self.query_patterns.values(),
                key=lambda x: x.execution_count,
                reverse=True
            )[:5],
            'optimization_opportunities': len(self.optimization_rules)
        }


class CacheOptimizer:
    """Optimize cache strategies based on access patterns."""
    
    def __init__(self):
        self.cache_strategies: Dict[str, CacheStrategy] = {}
        self.access_patterns: Dict[str, List[Dict]] = defaultdict(list)
        self.cache_stats: Dict[str, Dict] = defaultdict(lambda: {'hits': 0, 'misses': 0})
    
    def record_access(self, dataset_id: str,
                     access_type: str,  # 'read', 'write', 'refresh'
                     user_id: str,
                     query_params: Dict):
        """Record data access for cache optimization."""
        access_record = {
            'timestamp': datetime.now(),
            'access_type': access_type,
            'user_id': user_id,
            'params': query_params
        }
        
        self.access_patterns[dataset_id].append(access_record)
        
        # Update cache stats
        if access_type == 'read':
            # Check if cached
            if self._is_cached(dataset_id, query_params):
                self.cache_stats[dataset_id]['hits'] += 1
            else:
                self.cache_stats[dataset_id]['misses'] += 1
    
    def _is_cached(self, dataset_id: str, query_params: Dict) -> bool:
        """Check if data is in cache."""
        # Simplified check - in real system would check actual cache
        return False
    
    def optimize_cache_strategy(self, dataset_id: str) -> CacheStrategy:
        """Determine optimal cache strategy for dataset."""
        accesses = self.access_patterns.get(dataset_id, [])
        
        if not accesses:
            return None
        
        # Analyze access patterns
        read_count = sum(1 for a in accesses if a['access_type'] == 'read')
        write_count = sum(1 for a in accesses if a['access_type'] == 'write')
        
        unique_users = len(set(a['user_id'] for a in accesses))
        
        # Determine cache type
        if write_count == 0 and read_count > 10:
            cache_type = 'full'  # Read-only dataset
            ttl = 3600  # 1 hour
        elif read_count / max(write_count, 1) > 10:
            cache_type = 'aggregated'  # Mostly reads, cache aggregations
            ttl = 1800  # 30 minutes
        elif unique_users > 5:
            cache_type = 'partial'  # Shared dataset
            ttl = 600  # 10 minutes
        else:
            cache_type = 'none'  # Personal/small dataset
            ttl = 0
        
        # Calculate hit rate
        stats = self.cache_stats.get(dataset_id, {'hits': 0, 'misses': 0})
        total = stats['hits'] + stats['misses']
        hit_rate = stats['hits'] / total if total > 0 else 0
        
        strategy = CacheStrategy(
            strategy_id=f"cache_{dataset_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            dataset_id=dataset_id,
            cache_type=cache_type,
            ttl_seconds=ttl,
            invalidation_triggers=['write'] if write_count > 0 else [],
            hit_rate=hit_rate,
            memory_usage_mb=0,  # Would be calculated based on dataset size
            last_optimized=datetime.now()
        )
        
        self.cache_strategies[dataset_id] = strategy
        
        return strategy
    
    def get_cache_recommendations(self, dataset_id: str) -> List[str]:
        """Get cache recommendations."""
        strategy = self.cache_strategies.get(dataset_id)
        accesses = self.access_patterns.get(dataset_id, [])
        
        if not accesses:
            return ["No access data available - enable caching for frequently accessed datasets"]
        
        recommendations = []
        
        if strategy:
            if strategy.cache_type == 'full':
                recommendations.append(f"Enable full dataset caching with {strategy.ttl_seconds//60} minute TTL")
            elif strategy.cache_type == 'aggregated':
                recommendations.append("Cache aggregated results for common queries")
            
            if strategy.hit_rate < 0.5:
                recommendations.append("Cache hit rate is low - review cache strategy")
        
        # Analyze time-based patterns
        timestamps = [a['timestamp'] for a in accesses]
        if timestamps:
            hour_distribution = defaultdict(int)
            for ts in timestamps:
                hour_distribution[ts.hour] += 1
            
            peak_hours = sorted(hour_distribution.items(), key=lambda x: x[1], reverse=True)[:3]
            if peak_hours:
                recommendations.append(
                    f"Peak usage at hours: {', '.join(str(h) for h, _ in peak_hours)}. "
                    "Consider warming cache before peak times."
                )
        
        return recommendations


class ResourceLearner:
    """Learn optimal resource allocation."""
    
    def __init__(self):
        self.allocations: Dict[str, ResourceAllocation] = {}
        self.operation_history: List[Dict] = []
        self.efficiency_scores: Dict[str, List[float]] = defaultdict(list)
    
    def record_operation(self, operation_type: str,
                        cpu_cores: int,
                        memory_gb: float,
                        estimated_duration: float,
                        actual_duration: float,
                        priority: int = 5):
        """Record resource usage for learning."""
        allocation_id = f"alloc_{operation_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Calculate efficiency
        if estimated_duration > 0:
            efficiency = min(estimated_duration / actual_duration, 2.0)  # Cap at 2x
        else:
            efficiency = 1.0
        
        allocation = ResourceAllocation(
            allocation_id=allocation_id,
            operation_type=operation_type,
            cpu_cores=cpu_cores,
            memory_gb=memory_gb,
            priority=priority,
            estimated_duration=estimated_duration,
            actual_duration=actual_duration,
            efficiency_score=efficiency
        )
        
        self.allocations[allocation_id] = allocation
        self.efficiency_scores[operation_type].append(efficiency)
        
        self.operation_history.append({
            'allocation_id': allocation_id,
            'operation_type': operation_type,
            'resources': {'cpu': cpu_cores, 'memory': memory_gb},
            'efficiency': efficiency,
            'timestamp': datetime.now()
        })
    
    def suggest_resources(self, operation_type: str,
                         data_size_mb: float,
                         complexity: str = 'medium') -> Dict[str, Any]:
        """Suggest optimal resource allocation."""
        # Get historical data for this operation type
        historical = [a for a in self.allocations.values() if a.operation_type == operation_type]
        
        if not historical:
            # Default suggestions based on data size
            return self._default_resource_suggestion(data_size_mb, complexity)
        
        # Analyze successful allocations (high efficiency)
        successful = [a for a in historical if a.efficiency_score >= 0.8]
        
        if successful:
            # Average successful configurations
            avg_cpu = np.mean([a.cpu_cores for a in successful])
            avg_memory = np.mean([a.memory_gb for a in successful])
            
            return {
                'recommended_cpu_cores': int(avg_cpu),
                'recommended_memory_gb': round(avg_memory, 1),
                'basis': f'Based on {len(successful)} successful executions',
                'expected_efficiency': 0.85
            }
        
        return self._default_resource_suggestion(data_size_mb, complexity)
    
    def _default_resource_suggestion(self, data_size_mb: float,
                                   complexity: str) -> Dict[str, Any]:
        """Default resource suggestion based on data size."""
        # Base resources
        base_cpu = 2
        base_memory = 4
        
        # Scale with data size
        if data_size_mb < 100:
            scale_factor = 1
        elif data_size_mb < 1000:
            scale_factor = 2
        elif data_size_mb < 10000:
            scale_factor = 4
        else:
            scale_factor = 8
        
        # Adjust for complexity
        complexity_multiplier = {'low': 0.5, 'medium': 1.0, 'high': 2.0}.get(complexity, 1.0)
        
        return {
            'recommended_cpu_cores': int(base_cpu * scale_factor * complexity_multiplier),
            'recommended_memory_gb': round(base_memory * scale_factor * complexity_multiplier, 1),
            'basis': 'Default sizing based on data volume',
            'expected_efficiency': 0.7
        }
    
    def get_resource_efficiency_report(self) -> Dict[str, Any]:
        """Get resource efficiency report."""
        if not self.allocations:
            return {'message': 'No resource allocation data'}
        
        by_type = defaultdict(list)
        for alloc in self.allocations.values():
            by_type[alloc.operation_type].append(alloc.efficiency_score)
        
        return {
            'total_operations': len(self.allocations),
            'efficiency_by_type': {
                op_type: {
                    'avg_efficiency': round(np.mean(scores), 2),
                    'min_efficiency': round(min(scores), 2),
                    'max_efficiency': round(max(scores), 2),
                    'count': len(scores)
                }
                for op_type, scores in by_type.items()
            },
            'overall_efficiency': round(np.mean([a.efficiency_score for a in self.allocations.values()]), 2),
            'optimization_opportunities': [
                op_type for op_type, scores in by_type.items()
                if np.mean(scores) < 0.7
            ]
        }


class PerformanceLearningEngine:
    """Main performance learning engine."""
    
    def __init__(self):
        self.query_optimizer = QueryOptimizer()
        self.cache_optimizer = CacheOptimizer()
        self.resource_learner = ResourceLearner()
    
    def learn_from_operation(self, operation_type: str,
                            operation_details: Dict,
                            performance_metrics: Dict):
        """Learn from any operation."""
        # Record query if applicable
        if 'query_signature' in operation_details:
            self.query_optimizer.record_query(
                operation_details['query_signature'],
                operation_details.get('table_columns', []),
                operation_details.get('filter_columns', []),
                performance_metrics.get('execution_time', 0)
            )
        
        # Record resource usage
        if 'resources' in operation_details:
            self.resource_learner.record_operation(
                operation_type=operation_type,
                cpu_cores=operation_details['resources'].get('cpu', 1),
                memory_gb=operation_details['resources'].get('memory', 4),
                estimated_duration=performance_metrics.get('estimated_duration', 0),
                actual_duration=performance_metrics.get('actual_duration', 0),
                priority=operation_details.get('priority', 5)
            )
        
        # Record cache access
        if 'dataset_id' in operation_details:
            self.cache_optimizer.record_access(
                operation_details['dataset_id'],
                operation_details.get('access_type', 'read'),
                operation_details.get('user_id', 'unknown'),
                operation_details.get('query_params', {})
            )
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get comprehensive optimization report."""
        return {
            'query_optimization': self.query_optimizer.get_performance_report(),
            'resource_efficiency': self.resource_learner.get_resource_efficiency_report(),
            'cache_strategies': {
                dataset_id: {
                    'strategy': strategy.cache_type,
                    'hit_rate': strategy.hit_rate,
                    'ttl_seconds': strategy.ttl_seconds
                }
                for dataset_id, strategy in self.cache_optimizer.cache_strategies.items()
            }
        }
    
    def suggest_optimizations(self, context: Dict) -> List[Dict]:
        """Suggest optimizations based on context."""
        suggestions = []
        
        # Query optimizations
        if 'query_signature' in context:
            pattern_id = hashlib.md5(context['query_signature'].encode()).hexdigest()[:12]
            query_suggestions = self.query_optimizer.get_optimization_suggestions(pattern_id)
            for sugg in query_suggestions:
                suggestions.append({
                    'type': 'query',
                    'suggestion': sugg,
                    'priority': 'high'
                })
        
        # Cache optimizations
        if 'dataset_id' in context:
            cache_suggestions = self.cache_optimizer.get_cache_recommendations(context['dataset_id'])
            for sugg in cache_suggestions:
                suggestions.append({
                    'type': 'cache',
                    'suggestion': sugg,
                    'priority': 'medium'
                })
        
        # Resource optimizations
        if 'operation_type' in context:
            resource_sugg = self.resource_learner.suggest_resources(
                context['operation_type'],
                context.get('data_size_mb', 100)
            )
            suggestions.append({
                'type': 'resources',
                'suggestion': f"Allocate {resource_sugg['recommended_cpu_cores']} CPUs and "
                            f"{resource_sugg['recommended_memory_gb']}GB memory",
                'details': resource_sugg,
                'priority': 'medium'
            })
        
        return suggestions


# Global instance
performance_learning = PerformanceLearningEngine()


# Convenience functions
def record_query_execution(query_signature: str,
                          table_columns: List[str],
                          filter_columns: List[str],
                          execution_time: float):
    """Quick function to record query."""
    performance_learning.query_optimizer.record_query(
        query_signature, table_columns, filter_columns, execution_time
    )


def get_query_optimizations(query_signature: str) -> List[str]:
    """Quick function to get query optimizations."""
    pattern_id = hashlib.md5(query_signature.encode()).hexdigest()[:12]
    return performance_learning.query_optimizer.get_optimization_suggestions(pattern_id)


def suggest_resources(operation_type: str,
                     data_size_mb: float) -> Dict[str, Any]:
    """Quick function to suggest resources."""
    return performance_learning.resource_learner.suggest_resources(operation_type, data_size_mb)


def get_performance_report() -> Dict[str, Any]:
    """Quick function to get performance report."""
    return performance_learning.get_optimization_report()

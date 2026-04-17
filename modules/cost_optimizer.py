"""
Query Cost Optimization & Tracking Module
Provides query cost estimation, performance tracking, and optimization recommendations
"""
import time
import psutil
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum
import hashlib
import re


class QueryComplexity(Enum):
    """Query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    VERY_COMPLEX = "very_complex"


@dataclass
class QueryCost:
    """Query cost estimation."""
    estimated_time_ms: float
    estimated_cpu_percent: float
    estimated_memory_mb: float
    estimated_io_ops: int
    data_volume_mb: float
    complexity: QueryComplexity
    confidence: float
    warnings: List[str] = field(default_factory=list)
    optimization_suggestions: List[str] = field(default_factory=list)


@dataclass
class QueryExecution:
    """Actual query execution metrics."""
    query_id: str
    query_hash: str
    query_text: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    cpu_percent: float = 0.0
    memory_peak_mb: float = 0.0
    rows_scanned: int = 0
    rows_returned: int = 0
    cache_hit: bool = False
    error: Optional[str] = None
    user_id: Optional[str] = None


class CostEstimator:
    """Estimate query costs before execution."""
    
    def __init__(self):
        self.baseline_metrics = {
            'simple_query_time_ms': 100,
            'moderate_query_time_ms': 500,
            'complex_query_time_ms': 2000,
            'very_complex_query_time_ms': 5000
        }
    
    def estimate_pandas_query(self, df: pd.DataFrame, 
                             operations: List[str]) -> QueryCost:
        """
        Estimate cost of pandas operations.
        
        Args:
            df: Input DataFrame
            operations: List of operations to perform
            
        Returns:
            QueryCost estimation
        """
        rows = len(df)
        cols = len(df.columns)
        data_volume = df.memory_usage(deep=True).sum() / (1024 * 1024)
        
        # Base time calculation
        base_time = 0
        complexity_score = 0
        warnings = []
        suggestions = []
        
        for op in operations:
            if op in ['filter', 'head', 'tail']:
                base_time += rows * 0.001  # 1 microsecond per row
                complexity_score += 1
            
            elif op in ['groupby', 'pivot']:
                base_time += rows * np.log(rows) * 0.001
                complexity_score += 3
                
                # Check for high cardinality
                if rows > 100000:
                    warnings.append("High row count - groupby may be slow")
                    suggestions.append("Consider sampling or filtering before groupby")
            
            elif op in ['join', 'merge']:
                base_time += rows * 2 * 0.001
                complexity_score += 4
                
                if data_volume > 100:
                    warnings.append("Large data volume for join operation")
                    suggestions.append("Consider using merge on indexed columns")
            
            elif op in ['sort']:
                base_time += rows * np.log(rows) * 0.002
                complexity_score += 2
            
            elif op == 'apply':
                base_time += rows * 0.01  # 10 microseconds per row (function call overhead)
                complexity_score += 5
                warnings.append("apply() is slow - consider vectorized operations")
                suggestions.append("Replace apply with vectorized pandas operations")
        
        # Determine complexity
        if complexity_score <= 3:
            complexity = QueryComplexity.SIMPLE
        elif complexity_score <= 6:
            complexity = QueryComplexity.MODERATE
        elif complexity_score <= 10:
            complexity = QueryComplexity.COMPLEX
        else:
            complexity = QueryComplexity.VERY_COMPLEX
        
        # Memory estimation
        estimated_memory = data_volume * (1 + len(operations) * 0.5)  # Each operation may create copies
        
        # CPU estimation
        estimated_cpu = min(100, 20 + complexity_score * 5)
        
        return QueryCost(
            estimated_time_ms=base_time,
            estimated_cpu_percent=estimated_cpu,
            estimated_memory_mb=estimated_memory,
            estimated_io_ops=rows * len(operations),
            data_volume_mb=data_volume,
            complexity=complexity,
            confidence=0.8,
            warnings=warnings,
            optimization_suggestions=suggestions
        )
    
    def estimate_sql_query(self, query: str, 
                          table_sizes: Dict[str, int]) -> QueryCost:
        """Estimate SQL query cost."""
        query_lower = query.lower()
        
        complexity_score = 0
        warnings = []
        suggestions = []
        
        # Check for expensive operations
        if 'select *' in query_lower:
            warnings.append("SELECT * retrieves all columns - specify only needed columns")
            suggestions.append("Replace SELECT * with specific column names")
            complexity_score += 1
        
        if query_lower.count('join') > 2:
            warnings.append(f"Multiple joins detected ({query_lower.count('join')})")
            suggestions.append("Consider breaking into multiple queries or using CTEs")
            complexity_score += query_lower.count('join') * 2
        
        if 'subquery' in query_lower or query_lower.count('select') > 1:
            complexity_score += 3
        
        if 'order by' in query_lower:
            complexity_score += 1
        
        if 'group by' in query_lower:
            complexity_score += 2
        
        if 'distinct' in query_lower:
            warnings.append("DISTINCT is expensive - consider if really needed")
            complexity_score += 2
        
        # Estimate data volume
        total_rows = sum(table_sizes.values())
        
        # Determine complexity
        if complexity_score <= 2:
            complexity = QueryComplexity.SIMPLE
            base_time = 50
        elif complexity_score <= 5:
            complexity = QueryComplexity.MODERATE
            base_time = 200
        elif complexity_score <= 10:
            complexity = QueryComplexity.COMPLEX
            base_time = 1000
        else:
            complexity = QueryComplexity.VERY_COMPLEX
            base_time = 5000
        
        return QueryCost(
            estimated_time_ms=base_time,
            estimated_cpu_percent=30 + complexity_score * 5,
            estimated_memory_mb=total_rows * 0.01,
            estimated_io_ops=total_rows,
            data_volume_mb=total_rows * 0.01,
            complexity=complexity,
            confidence=0.7,
            warnings=warnings,
            optimization_suggestions=suggestions
        )


class QueryProfiler:
    """Profile actual query execution."""
    
    def __init__(self):
        self.executions: deque = deque(maxlen=1000)
        self.query_patterns: Dict[str, List[QueryExecution]] = defaultdict(list)
    
    def profile_execution(self, func):
        """Decorator to profile function execution."""
        def wrapper(*args, **kwargs):
            query_id = str(hash(func.__name__))[:8]
            
            # Get memory before
            process = psutil.Process()
            mem_before = process.memory_info().rss / 1024 / 1024
            
            # Execute
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                error = None
            except Exception as e:
                error = str(e)
                result = None
            
            end_time = time.time()
            
            # Get memory after
            mem_after = process.memory_info().rss / 1024 / 1024
            
            # Get CPU
            cpu_percent = process.cpu_percent()
            
            execution = QueryExecution(
                query_id=query_id,
                query_hash=hashlib.md5(func.__name__.encode()).hexdigest()[:8],
                query_text=func.__name__,
                start_time=datetime.fromtimestamp(start_time),
                end_time=datetime.fromtimestamp(end_time),
                duration_ms=(end_time - start_time) * 1000,
                cpu_percent=cpu_percent,
                memory_peak_mb=mem_after - mem_before,
                error=error
            )
            
            self.executions.append(execution)
            self.query_patterns[execution.query_hash].append(execution)
            
            return result
        
        return wrapper
    
    def record_execution(self, query_text: str, 
                        duration_ms: float,
                        rows_scanned: int = 0,
                        rows_returned: int = 0,
                        cache_hit: bool = False,
                        user_id: str = None) -> QueryExecution:
        """Record a query execution."""
        query_hash = hashlib.md5(query_text.encode()).hexdigest()[:12]
        
        execution = QueryExecution(
            query_id=str(uuid.uuid4())[:8],
            query_hash=query_hash,
            query_text=query_text[:200],  # Truncate
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration_ms=duration_ms,
            rows_scanned=rows_scanned,
            rows_returned=rows_returned,
            cache_hit=cache_hit,
            user_id=user_id
        )
        
        self.executions.append(execution)
        self.query_patterns[query_hash].append(execution)
        
        return execution
    
    def get_slow_queries(self, threshold_ms: float = 1000) -> List[QueryExecution]:
        """Get queries slower than threshold."""
        return [e for e in self.executions if e.duration_ms > threshold_ms]
    
    def get_query_stats(self, query_hash: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for a query or all queries."""
        if query_hash:
            executions = self.query_patterns.get(query_hash, [])
        else:
            executions = list(self.executions)
        
        if not executions:
            return {}
        
        durations = [e.duration_ms for e in executions]
        
        return {
            'execution_count': len(executions),
            'avg_duration_ms': np.mean(durations),
            'p50_duration_ms': np.percentile(durations, 50),
            'p95_duration_ms': np.percentile(durations, 95),
            'p99_duration_ms': np.percentile(durations, 99),
            'max_duration_ms': np.max(durations),
            'min_duration_ms': np.min(durations),
            'error_rate': len([e for e in executions if e.error]) / len(executions),
            'cache_hit_rate': len([e for e in executions if e.cache_hit]) / len(executions)
        }
    
    def get_performance_report(self, hours: int = 24) -> Dict[str, Any]:
        """Generate performance report."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [e for e in self.executions if e.start_time > cutoff]
        
        if not recent:
            return {'message': 'No recent query data'}
        
        # Group by hour
        hourly_stats = defaultdict(lambda: {'count': 0, 'total_time': 0, 'errors': 0})
        
        for e in recent:
            hour = e.start_time.strftime('%Y-%m-%d %H:00')
            hourly_stats[hour]['count'] += 1
            hourly_stats[hour]['total_time'] += e.duration_ms
            if e.error:
                hourly_stats[hour]['errors'] += 1
        
        return {
            'period_hours': hours,
            'total_queries': len(recent),
            'avg_duration_ms': np.mean([e.duration_ms for e in recent]),
            'slow_queries': len([e for e in recent if e.duration_ms > 1000]),
            'error_count': len([e for e in recent if e.error]),
            'hourly_breakdown': dict(hourly_stats),
            'top_slow_queries': self._get_top_slow_queries(recent, 5)
        }
    
    def _get_top_slow_queries(self, executions: List[QueryExecution],
                              n: int) -> List[Dict]:
        """Get top N slowest queries."""
        sorted_execs = sorted(executions, key=lambda x: x.duration_ms, reverse=True)
        
        return [
            {
                'query_hash': e.query_hash,
                'query_text': e.query_text[:100],
                'duration_ms': e.duration_ms,
                'timestamp': e.start_time.isoformat()
            }
            for e in sorted_execs[:n]
        ]


class QueryOptimizer:
    """Provide query optimization recommendations."""
    
    @staticmethod
    def optimize_pandas_query(df: pd.DataFrame, 
                             operations: List[str]) -> List[str]:
        """Get optimization suggestions for pandas operations."""
        suggestions = []
        
        # Check for iterative operations
        if 'iterrows' in str(operations):
            suggestions.append("Replace iterrows() with itertuples() or vectorized operations")
        
        if 'apply' in operations and len(df) > 10000:
            suggestions.append("Large apply() detected - consider vectorized alternatives")
        
        # Memory optimization
        mem_usage = df.memory_usage(deep=True).sum() / 1024 / 1024
        if mem_usage > 500:
            suggestions.append("Large DataFrame detected - consider chunking or using Dask")
        
        # Categorical optimization
        for col in df.select_dtypes(include=['object']).columns:
            if df[col].nunique() / len(df) < 0.5:
                suggestions.append(f"Column '{col}' has low cardinality - convert to category type")
        
        # Index optimization
        if any(op in operations for op in ['merge', 'join']):
            suggestions.append("For joins, ensure both DataFrames are indexed on join keys")
        
        return suggestions
    
    @staticmethod
    def optimize_sql_query(query: str) -> Tuple[str, List[str]]:
        """
        Optimize SQL query and return optimized version with suggestions.
        """
        suggestions = []
        optimized = query
        
        # Replace SELECT *
        if 'select *' in query.lower():
            suggestions.append("Replace SELECT * with specific columns")
        
        # Check for missing WHERE
        if 'where' not in query.lower() and 'select' in query.lower():
            suggestions.append("Add WHERE clause to limit result set")
        
        # Check for implicit cross joins
        if 'from' in query.lower() and ',' in query.lower() and 'join' not in query.lower():
            suggestions.append("Use explicit JOIN syntax instead of comma-separated tables")
        
        # Check for OR in WHERE
        if ' or ' in query.lower():
            suggestions.append("Consider using UNION instead of OR for better performance")
        
        # Check for functions on indexed columns
        func_pattern = r'\b(lower|upper|trim|substring)\s*\([^)]+\)\s*=\s*'
        if re.search(func_pattern, query, re.IGNORECASE):
            suggestions.append("Avoid functions on indexed columns - prevents index usage")
        
        # Suggest LIMIT for large tables
        if 'limit' not in query.lower() and 'top' not in query.lower():
            suggestions.append("Add LIMIT clause for exploratory queries")
        
        return optimized, suggestions
    
    @staticmethod
    def suggest_index(df: pd.DataFrame, 
                     query_patterns: List[str]) -> List[str]:
        """Suggest column indexing for faster queries."""
        suggestions = []
        
        # Suggest index for frequently filtered columns
        for col in df.columns:
            col_lower = col.lower()
            
            # Common filtering columns
            if any(keyword in col_lower for keyword in ['id', 'key', 'code', 'date', 'status']):
                if df[col].nunique() / len(df) > 0.1:  # Reasonable cardinality
                    suggestions.append(f"Consider indexing column: {col}")
        
        return suggestions


class BudgetManager:
    """Manage query budget and costs."""
    
    def __init__(self):
        self.daily_budget: Dict[str, float] = {}  # user_id -> budget
        self.daily_usage: Dict[str, float] = defaultdict(float)  # user_id -> usage
        self.query_costs: Dict[str, float] = {}  # query_hash -> avg cost
    
    def set_budget(self, user_id: str, daily_budget_usd: float):
        """Set daily query budget for user."""
        self.daily_budget[user_id] = daily_budget_usd
    
    def estimate_query_cost(self, query_hash: str) -> float:
        """Estimate query cost in USD."""
        # Mock pricing - would use actual cloud provider pricing
        base_cost = self.query_costs.get(query_hash, 0.01)
        return base_cost
    
    def charge_query(self, user_id: str, query_hash: str,
                    execution_time_ms: float,
                    data_scanned_mb: float) -> Dict[str, Any]:
        """
        Charge for query execution.
        
        Returns:
            Charge details
        """
        # Calculate cost (mock pricing)
        compute_cost = (execution_time_ms / 1000) * 0.0001  # $0.0001 per second
        storage_cost = data_scanned_mb * 0.00001  # $0.00001 per MB
        
        total_cost = compute_cost + storage_cost
        
        # Check budget
        budget = self.daily_budget.get(user_id, float('inf'))
        current_usage = self.daily_usage[user_id]
        
        if current_usage + total_cost > budget:
            return {
                'allowed': False,
                'reason': 'Budget exceeded',
                'current_usage': current_usage,
                'budget': budget,
                'query_cost': total_cost
            }
        
        # Charge
        self.daily_usage[user_id] += total_cost
        
        return {
            'allowed': True,
            'compute_cost': compute_cost,
            'storage_cost': storage_cost,
            'total_cost': total_cost,
            'remaining_budget': budget - self.daily_usage[user_id]
        }
    
    def reset_daily_usage(self):
        """Reset daily usage counters."""
        self.daily_usage.clear()
    
    def get_usage_report(self, user_id: str) -> Dict[str, Any]:
        """Get usage report for user."""
        return {
            'user_id': user_id,
            'daily_budget': self.daily_budget.get(user_id, 'Unlimited'),
            'daily_usage': self.daily_usage.get(user_id, 0),
            'remaining': self.daily_budget.get(user_id, 0) - self.daily_usage.get(user_id, 0),
            'utilization_pct': (self.daily_usage.get(user_id, 0) / 
                              self.daily_budget.get(user_id, 1)) * 100
        }


# Global instances
cost_estimator = CostEstimator()
query_profiler = QueryProfiler()
query_optimizer = QueryOptimizer()
budget_manager = BudgetManager()

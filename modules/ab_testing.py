"""
A/B Testing Framework Module
Experimentation platform with statistical significance testing
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import random


class ExperimentStatus(Enum):
    """Experiment status."""
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ExperimentType(Enum):
    """Types of experiments."""
    A_B = "a_b"
    MULTIVARIATE = "multivariate"
    BANDIT = "bandit"
    SWITCHBACK = "switchback"


@dataclass
class Variant:
    """Experiment variant."""
    variant_id: str
    name: str
    traffic_allocation: float  # 0-1
    config: Dict[str, Any]  # Variant configuration
    is_control: bool = False
    description: str = ""


@dataclass
class Experiment:
    """A/B test experiment definition."""
    experiment_id: str
    name: str
    description: str
    experiment_type: ExperimentType
    status: ExperimentStatus
    variants: List[Variant]
    primary_metric: str
    secondary_metrics: List[str]
    start_date: datetime
    end_date: Optional[datetime]
    minimum_sample_size: int
    target_sample_size: int
    created_by: str
    created_at: datetime
    targeting_rules: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExperimentEvent:
    """Event recorded during experiment."""
    experiment_id: str
    user_id: str
    variant_id: str
    event_type: str  # 'exposure', 'conversion', 'metric'
    timestamp: datetime
    metric_value: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StatisticalResult:
    """Statistical test result."""
    variant_id: str
    sample_size: int
    mean: float
    std: float
    conversion_rate: Optional[float] = None
    lift_vs_control: Optional[float] = None
    p_value: Optional[float] = None
    confidence_interval: Optional[Tuple[float, float]] = None
    is_significant: bool = False
    power: float = 0.0


class ExperimentationEngine:
    """Main experimentation engine."""
    
    def __init__(self):
        self.experiments: Dict[str, Experiment] = {}
        self.events: List[ExperimentEvent] = []
        self.user_assignments: Dict[str, Dict[str, str]] = {}  # experiment_id -> user_id -> variant_id
    
    def create_experiment(self, name: str, description: str,
                         experiment_type: ExperimentType,
                         variants: List[Variant],
                         primary_metric: str,
                         secondary_metrics: List[str],
                         start_date: datetime,
                         end_date: Optional[datetime],
                         minimum_sample_size: int = 1000,
                         created_by: str = "system") -> Experiment:
        """Create new experiment."""
        experiment_id = f"exp_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Validate traffic allocation sums to 1
        total_traffic = sum(v.traffic_allocation for v in variants)
        if abs(total_traffic - 1.0) > 0.01:
            raise ValueError(f"Traffic allocation must sum to 1, got {total_traffic}")
        
        # Ensure exactly one control variant
        control_count = sum(1 for v in variants if v.is_control)
        if control_count != 1:
            raise ValueError("Exactly one variant must be marked as control")
        
        experiment = Experiment(
            experiment_id=experiment_id,
            name=name,
            description=description,
            experiment_type=experiment_type,
            status=ExperimentStatus.DRAFT,
            variants=variants,
            primary_metric=primary_metric,
            secondary_metrics=secondary_metrics,
            start_date=start_date,
            end_date=end_date,
            minimum_sample_size=minimum_sample_size,
            target_sample_size=minimum_sample_size * 2,
            created_by=created_by
        )
        
        self.experiments[experiment_id] = experiment
        return experiment
    
    def start_experiment(self, experiment_id: str) -> bool:
        """Start experiment."""
        experiment = self.experiments.get(experiment_id)
        if not experiment:
            return False
        
        experiment.status = ExperimentStatus.RUNNING
        experiment.start_date = datetime.now()
        return True
    
    def stop_experiment(self, experiment_id: str) -> bool:
        """Stop experiment."""
        experiment = self.experiments.get(experiment_id)
        if not experiment:
            return False
        
        experiment.status = ExperimentStatus.COMPLETED
        experiment.end_date = datetime.now()
        return True
    
    def assign_user(self, experiment_id: str, user_id: str,
                   user_attributes: Dict = None) -> Optional[str]:
        """
        Assign user to variant.
        
        Returns:
            variant_id or None if not assigned
        """
        experiment = self.experiments.get(experiment_id)
        if not experiment:
            return None
        
        if experiment.status != ExperimentStatus.RUNNING:
            return None
        
        # Check if user already assigned
        if experiment_id in self.user_assignments:
            if user_id in self.user_assignments[experiment_id]:
                return self.user_assignments[experiment_id][user_id]
        
        # Check targeting rules
        if experiment.targeting_rules:
            if not self._meets_targeting(user_attributes, experiment.targeting_rules):
                return None
        
        # Assign based on hash for consistent assignment
        hash_input = f"{experiment_id}:{user_id}"
        hash_value = int(hashlib.md5(hash_input.encode()).hexdigest(), 16)
        assignment_value = (hash_value % 1000) / 1000  # 0-1
        
        # Find variant based on traffic allocation
        cumulative = 0
        for variant in experiment.variants:
            cumulative += variant.traffic_allocation
            if assignment_value <= cumulative:
                # Record assignment
                if experiment_id not in self.user_assignments:
                    self.user_assignments[experiment_id] = {}
                self.user_assignments[experiment_id][user_id] = variant.variant_id
                
                # Log exposure event
                self.record_event(experiment_id, user_id, variant.variant_id, 'exposure')
                
                return variant.variant_id
        
        # Fallback to last variant
        return experiment.variants[-1].variant_id
    
    def _meets_targeting(self, user_attributes: Dict,
                        rules: Dict) -> bool:
        """Check if user meets targeting criteria."""
        if not user_attributes:
            return False
        
        for key, value in rules.items():
            if key not in user_attributes:
                return False
            if user_attributes[key] != value:
                return False
        
        return True
    
    def record_event(self, experiment_id: str, user_id: str,
                    variant_id: str, event_type: str,
                    metric_value: float = None,
                    metadata: Dict = None):
        """Record experiment event."""
        event = ExperimentEvent(
            experiment_id=experiment_id,
            user_id=user_id,
            variant_id=variant_id,
            event_type=event_type,
            timestamp=datetime.now(),
            metric_value=metric_value,
            metadata=metadata or {}
        )
        
        self.events.append(event)
    
    def record_conversion(self, experiment_id: str, user_id: str,
                         conversion_value: float = 1.0):
        """Record conversion event."""
        # Find user's variant
        variant_id = None
        if experiment_id in self.user_assignments:
            variant_id = self.user_assignments[experiment_id].get(user_id)
        
        if variant_id:
            self.record_event(
                experiment_id, user_id, variant_id,
                'conversion', conversion_value
            )


class StatisticalAnalyzer:
    """Statistical analysis for experiments."""
    
    @staticmethod
    def calculate_sample_size(baseline_rate: float,
                             minimum_detectable_effect: float,
                             alpha: float = 0.05,
                             power: float = 0.8) -> int:
        """
        Calculate required sample size per variant.
        
        Uses standard power calculation formula.
        """
        from scipy import stats
        
        # Z-scores
        z_alpha = stats.norm.ppf(1 - alpha / 2)
        z_beta = stats.norm.ppf(power)
        
        # Pooled proportion
        p1 = baseline_rate
        p2 = baseline_rate * (1 + minimum_detectable_effect)
        p_avg = (p1 + p2) / 2
        
        # Sample size formula for two-proportion z-test
        numerator = (2 * z_alpha * np.sqrt(p_avg * (1 - p_avg)) +
                     z_beta * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
        denominator = (p2 - p1) ** 2
        
        sample_size = int(np.ceil(numerator / denominator))
        
        return sample_size
    
    @staticmethod
    def analyze_experiment(experiment: Experiment,
                          events: List[ExperimentEvent]) -> Dict[str, StatisticalResult]:
        """Analyze experiment results."""
        results = {}
        
        # Group events by variant
        variant_events = {}
        for event in events:
            if event.experiment_id != experiment.experiment_id:
                continue
            
            if event.variant_id not in variant_events:
                variant_events[event.variant_id] = []
            variant_events[event.variant_id].append(event)
        
        # Find control variant
        control_variant = next(v for v in experiment.variants if v.is_control)
        control_events = variant_events.get(control_variant.variant_id, [])
        
        control_stats = StatisticalAnalyzer._calculate_variant_stats(
            control_events, experiment.primary_metric
        )
        results[control_variant.variant_id] = control_stats
        
        # Analyze treatment variants
        for variant in experiment.variants:
            if variant.is_control:
                continue
            
            variant_events_list = variant_events.get(variant.variant_id, [])
            variant_stats = StatisticalAnalyzer._calculate_variant_stats(
                variant_events_list, experiment.primary_metric
            )
            
            # Compare to control
            comparison = StatisticalAnalyzer._compare_variants(
                control_stats, variant_stats
            )
            
            variant_stats.lift_vs_control = comparison['lift']
            variant_stats.p_value = comparison['p_value']
            variant_stats.confidence_interval = comparison['ci']
            variant_stats.is_significant = comparison['p_value'] < 0.05
            
            results[variant.variant_id] = variant_stats
        
        return results
    
    @staticmethod
    def _calculate_variant_stats(events: List[ExperimentEvent],
                                metric: str) -> StatisticalResult:
        """Calculate statistics for variant."""
        # Get exposures
        exposures = [e for e in events if e.event_type == 'exposure']
        
        # Get conversions
        conversions = [e for e in events if e.event_type == 'conversion']
        
        # Calculate conversion rate
        conversion_rate = len(conversions) / len(exposures) if exposures else 0
        
        # Calculate metric statistics
        metric_values = [e.metric_value for e in events 
                        if e.metric_value is not None]
        
        if metric_values:
            mean = np.mean(metric_values)
            std = np.std(metric_values)
        else:
            mean = 0
            std = 0
        
        return StatisticalResult(
            variant_id=events[0].variant_id if events else "",
            sample_size=len(exposures),
            mean=mean,
            std=std,
            conversion_rate=conversion_rate
        )
    
    @staticmethod
    def _compare_variants(control: StatisticalResult,
                         treatment: StatisticalResult) -> Dict[str, Any]:
        """Compare treatment to control."""
        from scipy import stats
        
        # Calculate lift
        if control.conversion_rate > 0:
            lift = (treatment.conversion_rate - control.conversion_rate) / control.conversion_rate
        else:
            lift = 0
        
        # Two-proportion z-test
        # Pooled proportion
        p_pooled = ((control.conversion_rate * control.sample_size +
                    treatment.conversion_rate * treatment.sample_size) /
                   (control.sample_size + treatment.sample_size))
        
        # Standard error
        se = np.sqrt(p_pooled * (1 - p_pooled) * 
                    (1/control.sample_size + 1/treatment.sample_size))
        
        if se > 0:
            # Z-score
            z = (treatment.conversion_rate - control.conversion_rate) / se
            
            # Two-tailed p-value
            p_value = 2 * (1 - stats.norm.cdf(abs(z)))
            
            # Confidence interval
            diff = treatment.conversion_rate - control.conversion_rate
            ci_margin = 1.96 * se
            ci = (diff - ci_margin, diff + ci_margin)
        else:
            p_value = 1.0
            ci = (0, 0)
        
        return {
            'lift': lift,
            'p_value': p_value,
            'ci': ci
        }


class ExperimentReportGenerator:
    """Generate experiment reports."""
    
    @staticmethod
    def generate_report(experiment: Experiment,
                       results: Dict[str, StatisticalResult]) -> Dict[str, Any]:
        """Generate experiment report."""
        # Find control
        control = next((r for r in results.values() if r.variant_id.startswith('control')), None)
        
        if not control:
            control = list(results.values())[0]
        
        # Find best variant
        best_variant = max(
            results.values(),
            key=lambda r: r.conversion_rate or 0
        )
        
        report = {
            'experiment_id': experiment.experiment_id,
            'name': experiment.name,
            'status': experiment.status.value,
            'primary_metric': experiment.primary_metric,
            'duration_days': (datetime.now() - experiment.start_date).days,
            'total_participants': sum(r.sample_size for r in results.values()),
            'control_variant': {
                'variant_id': control.variant_id,
                'sample_size': control.sample_size,
                'conversion_rate': control.conversion_rate,
                'mean': control.mean
            },
            'treatment_variants': [
                {
                    'variant_id': r.variant_id,
                    'sample_size': r.sample_size,
                    'conversion_rate': r.conversion_rate,
                    'lift': r.lift_vs_control,
                    'p_value': r.p_value,
                    'significant': r.is_significant,
                    'ci_lower': r.confidence_interval[0] if r.confidence_interval else None,
                    'ci_upper': r.confidence_interval[1] if r.confidence_interval else None
                }
                for r in results.values()
                if r.variant_id != control.variant_id
            ],
            'recommendation': 'none'
        }
        
        # Generate recommendation
        significant_variants = [r for r in results.values() 
                               if r.is_significant and r.variant_id != control.variant_id]
        
        if significant_variants:
            winner = max(significant_variants, key=lambda r: r.lift_vs_control or 0)
            if winner.lift_vs_control > 0:
                report['recommendation'] = f"rollout_{winner.variant_id}"
            else:
                report['recommendation'] = "keep_control"
        else:
            report['recommendation'] = "continue_test"
        
        return report


# Global instances
experiment_engine = ExperimentationEngine()
statistical_analyzer = StatisticalAnalyzer()
report_generator = ExperimentReportGenerator()


# Convenience functions
def create_ab_test(name: str, control_config: Dict,
                  treatment_config: Dict,
                  traffic_split: float = 0.5,
                  metric: str = "conversion") -> Experiment:
    """Quick function to create A/B test."""
    variants = [
        Variant(variant_id="control", name="Control",
               traffic_allocation=1-traffic_split, config=control_config, is_control=True),
        Variant(variant_id="treatment", name="Treatment",
               traffic_split=traffic_split, config=treatment_config)
    ]
    
    return experiment_engine.create_experiment(
        name=name,
        description=f"A/B test: {name}",
        experiment_type=ExperimentType.A_B,
        variants=variants,
        primary_metric=metric,
        secondary_metrics=[],
        start_date=datetime.now(),
        end_date=datetime.now() + timedelta(days=14)
    )


def get_user_variant(experiment_id: str, user_id: str) -> str:
    """Quick function to get user's variant."""
    return experiment_engine.assign_user(experiment_id, user_id)


def analyze_test(experiment_id: str) -> Dict:
    """Quick function to analyze experiment."""
    experiment = experiment_engine.experiments.get(experiment_id)
    if not experiment:
        return {}
    
    results = statistical_analyzer.analyze_experiment(
        experiment, experiment_engine.events
    )
    
    return report_generator.generate_report(experiment, results)

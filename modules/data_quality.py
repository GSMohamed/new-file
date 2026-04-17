"""
Advanced Data Quality & Validation Rules Module
Provides comprehensive data quality framework with validation rules
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import re
import json


class QualitySeverity(Enum):
    """Data quality issue severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class QualityRule:
    """Data quality validation rule."""
    name: str
    column: str
    rule_type: str
    condition: Dict[str, Any]
    severity: QualitySeverity
    description: str
    auto_fix: bool = False
    fix_function: Optional[Callable] = None


@dataclass
class QualityIssue:
    """Data quality issue found."""
    rule_name: str
    column: str
    severity: QualitySeverity
    message: str
    affected_rows: List[int]
    sample_values: List[Any]
    recommendation: str
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class QualityReport:
    """Complete data quality report."""
    dataset_name: str
    total_rows: int
    total_columns: int
    overall_score: float
    issues: List[QualityIssue]
    summary: Dict[str, Any]
    generated_at: datetime = field(default_factory=datetime.now)


class ValidationRules:
    """Built-in validation rules."""
    
    @staticmethod
    def not_null(column: str, severity: QualitySeverity = QualitySeverity.ERROR) -> QualityRule:
        """Check for null values."""
        return QualityRule(
            name=f"{column}_not_null",
            column=column,
            rule_type="not_null",
            condition={},
            severity=severity,
            description=f"Column '{column}' should not contain null values",
            auto_fix=False
        )
    
    @staticmethod
    def unique(column: str, severity: QualitySeverity = QualitySeverity.ERROR) -> QualityRule:
        """Check for duplicate values."""
        return QualityRule(
            name=f"{column}_unique",
            column=column,
            rule_type="unique",
            condition={},
            severity=severity,
            description=f"Column '{column}' should contain unique values",
            auto_fix=False
        )
    
    @staticmethod
    def range_check(column: str, min_val: float, max_val: float,
                   severity: QualitySeverity = QualitySeverity.WARNING) -> QualityRule:
        """Check if values are within range."""
        return QualityRule(
            name=f"{column}_range",
            column=column,
            rule_type="range",
            condition={'min': min_val, 'max': max_val},
            severity=severity,
            description=f"Column '{column}' values should be between {min_val} and {max_val}",
            auto_fix=True,
            fix_function=lambda x: np.clip(x, min_val, max_val)
        )
    
    @staticmethod
    def pattern_match(column: str, pattern: str,
                     severity: QualitySeverity = QualitySeverity.WARNING) -> QualityRule:
        """Check if values match regex pattern."""
        return QualityRule(
            name=f"{column}_pattern",
            column=column,
            rule_type="pattern",
            condition={'pattern': pattern},
            severity=severity,
            description=f"Column '{column}' values should match pattern: {pattern}",
            auto_fix=False
        )
    
    @staticmethod
    def email_format(column: str, severity: QualitySeverity = QualitySeverity.ERROR) -> QualityRule:
        """Check email format."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return QualityRule(
            name=f"{column}_email",
            column=column,
            rule_type="email",
            condition={'pattern': email_pattern},
            severity=severity,
            description=f"Column '{column}' should contain valid email addresses",
            auto_fix=False
        )
    
    @staticmethod
    def date_format(column: str, date_format: str = '%Y-%m-%d',
                   severity: QualitySeverity = QualitySeverity.WARNING) -> QualityRule:
        """Check date format."""
        return QualityRule(
            name=f"{column}_date",
            column=column,
            rule_type="date_format",
            condition={'format': date_format},
            severity=severity,
            description=f"Column '{column}' should be in date format: {date_format}",
            auto_fix=True
        )
    
    @staticmethod
    def referential_integrity(column: str, reference_table: str, 
                             reference_column: str,
                             severity: QualitySeverity = QualitySeverity.ERROR) -> QualityRule:
        """Check referential integrity."""
        return QualityRule(
            name=f"{column}_referential",
            column=column,
            rule_type="referential",
            condition={'ref_table': reference_table, 'ref_column': reference_column},
            severity=severity,
            description=f"Column '{column}' values should exist in {reference_table}.{reference_column}",
            auto_fix=False
        )
    
    @staticmethod
    def custom_rule(column: str, rule_name: str, 
                   validation_func: Callable[[Any], bool],
                   severity: QualitySeverity = QualitySeverity.WARNING) -> QualityRule:
        """Create custom validation rule."""
        return QualityRule(
            name=f"{column}_{rule_name}",
            column=column,
            rule_type="custom",
            condition={'function': validation_func},
            severity=severity,
            description=f"Custom validation for column '{column}'",
            auto_fix=False
        )


class DataQualityEngine:
    """Main data quality validation engine."""
    
    def __init__(self):
        self.rules: List[QualityRule] = []
        self.rule_sets: Dict[str, List[QualityRule]] = {}
        self.validation_history: List[QualityReport] = []
    
    def add_rule(self, rule: QualityRule):
        """Add a validation rule."""
        self.rules.append(rule)
    
    def add_rules(self, rules: List[QualityRule]):
        """Add multiple rules."""
        self.rules.extend(rules)
    
    def create_rule_set(self, name: str, rules: List[QualityRule]):
        """Create a named rule set."""
        self.rule_sets[name] = rules
    
    def apply_rule_set(self, name: str):
        """Apply a rule set."""
        if name in self.rule_sets:
            self.rules.extend(self.rule_sets[name])
    
    def validate(self, df: pd.DataFrame, dataset_name: str = "dataset") -> QualityReport:
        """
        Validate DataFrame against all rules.
        
        Returns:
            QualityReport with all issues found
        """
        issues = []
        
        for rule in self.rules:
            issue = self._validate_rule(df, rule)
            if issue:
                issues.append(issue)
        
        # Calculate overall score
        overall_score = self._calculate_quality_score(df, issues)
        
        # Generate summary
        summary = self._generate_summary(df, issues)
        
        report = QualityReport(
            dataset_name=dataset_name,
            total_rows=len(df),
            total_columns=len(df.columns),
            overall_score=overall_score,
            issues=issues,
            summary=summary
        )
        
        self.validation_history.append(report)
        
        return report
    
    def _validate_rule(self, df: pd.DataFrame, rule: QualityRule) -> Optional[QualityIssue]:
        """Validate a single rule."""
        if rule.column not in df.columns:
            return QualityIssue(
                rule_name=rule.name,
                column=rule.column,
                severity=QualitySeverity.ERROR,
                message=f"Column '{rule.column}' not found in dataset",
                affected_rows=[],
                sample_values=[],
                recommendation="Check column name or add missing column"
            )
        
        column_data = df[rule.column]
        
        if rule.rule_type == "not_null":
            null_mask = column_data.isnull()
            if null_mask.any():
                affected_rows = df[null_mask].index.tolist()
                return QualityIssue(
                    rule_name=rule.name,
                    column=rule.column,
                    severity=rule.severity,
                    message=f"Found {len(affected_rows)} null values",
                    affected_rows=affected_rows[:10],
                    sample_values=[None],
                    recommendation="Fill missing values or remove rows"
                )
        
        elif rule.rule_type == "unique":
            duplicates = column_data.duplicated(keep=False)
            if duplicates.any():
                affected_rows = df[duplicates].index.tolist()
                dup_values = column_data[duplicates].unique()[:5].tolist()
                return QualityIssue(
                    rule_name=rule.name,
                    column=rule.column,
                    severity=rule.severity,
                    message=f"Found {duplicates.sum()} duplicate values",
                    affected_rows=affected_rows[:10],
                    sample_values=dup_values,
                    recommendation="Remove duplicates or investigate source"
                )
        
        elif rule.rule_type == "range":
            min_val = rule.condition['min']
            max_val = rule.condition['max']
            
            # Filter numeric values only
            numeric_mask = pd.to_numeric(column_data, errors='coerce').notna()
            numeric_data = pd.to_numeric(column_data[numeric_mask], errors='coerce')
            
            out_of_range = (numeric_data < min_val) | (numeric_data > max_val)
            if out_of_range.any():
                affected_rows = df[numeric_mask][out_of_range].index.tolist()
                return QualityIssue(
                    rule_name=rule.name,
                    column=rule.column,
                    severity=rule.severity,
                    message=f"Found {out_of_range.sum()} values outside range [{min_val}, {max_val}]",
                    affected_rows=affected_rows[:10],
                    sample_values=numeric_data[out_of_range].head(5).tolist(),
                    recommendation=f"Clip values to range or review data source"
                )
        
        elif rule.rule_type == "pattern":
            pattern = rule.condition['pattern']
            non_matching = ~column_data.astype(str).str.match(pattern, na=False)
            if non_matching.any():
                affected_rows = df[non_matching].index.tolist()
                return QualityIssue(
                    rule_name=rule.name,
                    column=rule.column,
                    severity=rule.severity,
                    message=f"Found {non_matching.sum()} values not matching pattern",
                    affected_rows=affected_rows[:10],
                    sample_values=column_data[non_matching].head(5).tolist(),
                    recommendation="Fix values to match required format"
                )
        
        elif rule.rule_type == "custom":
            validation_func = rule.condition['function']
            invalid_mask = ~column_data.apply(validation_func)
            if invalid_mask.any():
                affected_rows = df[invalid_mask].index.tolist()
                return QualityIssue(
                    rule_name=rule.name,
                    column=rule.column,
                    severity=rule.severity,
                    message=f"Found {invalid_mask.sum()} values failing custom validation",
                    affected_rows=affected_rows[:10],
                    sample_values=column_data[invalid_mask].head(5).tolist(),
                    recommendation="Review custom validation logic"
                )
        
        return None
    
    def _calculate_quality_score(self, df: pd.DataFrame, issues: List[QualityIssue]) -> float:
        """Calculate overall data quality score (0-100)."""
        if not issues:
            return 100.0
        
        total_rows = len(df)
        
        # Weight by severity
        severity_weights = {
            QualitySeverity.CRITICAL: 1.0,
            QualitySeverity.ERROR: 0.5,
            QualitySeverity.WARNING: 0.2,
            QualitySeverity.INFO: 0.05
        }
        
        total_penalty = 0
        for issue in issues:
            weight = severity_weights.get(issue.severity, 0.1)
            affected_count = len(issue.affected_rows)
            penalty = (affected_count / total_rows) * weight * 100
            total_penalty += min(penalty, weight * 100)  # Cap per issue
        
        score = max(0, 100 - total_penalty)
        return round(score, 2)
    
    def _generate_summary(self, df: pd.DataFrame, issues: List[QualityIssue]) -> Dict[str, Any]:
        """Generate summary statistics."""
        severity_counts = {
            'critical': len([i for i in issues if i.severity == QualitySeverity.CRITICAL]),
            'error': len([i for i in issues if i.severity == QualitySeverity.ERROR]),
            'warning': len([i for i in issues if i.severity == QualitySeverity.WARNING]),
            'info': len([i for i in issues if i.severity == QualitySeverity.INFO])
        }
        
        columns_affected = len(set(i.column for i in issues))
        
        # Completeness
        total_cells = len(df) * len(df.columns)
        null_cells = df.isnull().sum().sum()
        completeness = ((total_cells - null_cells) / total_cells) * 100
        
        # Uniqueness (for key columns)
        uniqueness_scores = {}
        for col in df.columns:
            if df[col].dtype == 'object':
                uniqueness = (df[col].nunique() / len(df)) * 100
                uniqueness_scores[col] = round(uniqueness, 2)
        
        return {
            'severity_counts': severity_counts,
            'total_issues': len(issues),
            'columns_affected': columns_affected,
            'completeness_pct': round(completeness, 2),
            'uniqueness_scores': uniqueness_scores,
            'rows_with_issues': len(set().union(*[set(i.affected_rows) for i in issues]))
        }
    
    def auto_fix(self, df: pd.DataFrame, report: QualityReport) -> pd.DataFrame:
        """Automatically fix issues where possible."""
        df_fixed = df.copy()
        
        for issue in report.issues:
            # Find rule
            rule = next((r for r in self.rules if r.name == issue.rule_name), None)
            if not rule or not rule.auto_fix:
                continue
            
            if rule.rule_type == "range" and rule.fix_function:
                min_val = rule.condition['min']
                max_val = rule.condition['max']
                df_fixed[rule.column] = df_fixed[rule.column].apply(
                    lambda x: min(max(x, min_val), max_val) if pd.notna(x) and isinstance(x, (int, float)) else x
                )
        
        return df_fixed
    
    def get_common_rules(self, domain: str = "general") -> List[QualityRule]:
        """Get common rule sets for different domains."""
        rules = {
            "general": [
                ValidationRules.not_null("id", QualitySeverity.ERROR),
                ValidationRules.not_null("name", QualitySeverity.WARNING),
            ],
            "ecommerce": [
                ValidationRules.not_null("product_id", QualitySeverity.ERROR),
                ValidationRules.not_null("price", QualitySeverity.ERROR),
                ValidationRules.range_check("price", 0, 1000000),
                ValidationRules.not_null("quantity", QualitySeverity.ERROR),
                ValidationRules.range_check("quantity", 0, 10000),
            ],
            "customer": [
                ValidationRules.not_null("customer_id", QualitySeverity.ERROR),
                ValidationRules.email_format("email", QualitySeverity.WARNING),
                ValidationRules.not_null("created_at", QualitySeverity.WARNING),
            ],
            "financial": [
                ValidationRules.not_null("transaction_id", QualitySeverity.ERROR),
                ValidationRules.not_null("amount", QualitySeverity.ERROR),
                ValidationRules.range_check("amount", -1000000000, 1000000000),
                ValidationRules.date_format("transaction_date"),
            ]
        }
        
        return rules.get(domain, rules["general"])


class DataProfiler:
    """Generate detailed data profiles."""
    
    @staticmethod
    def profile_column(series: pd.Series) -> Dict[str, Any]:
        """Generate profile for a single column."""
        profile = {
            'name': series.name,
            'dtype': str(series.dtype),
            'null_count': series.isnull().sum(),
            'null_pct': round(series.isnull().sum() / len(series) * 100, 2),
            'unique_count': series.nunique(),
            'unique_pct': round(series.nunique() / len(series) * 100, 2),
            'memory_usage': series.memory_usage(deep=True)
        }
        
        if series.dtype in ['int64', 'float64']:
            profile.update({
                'min': series.min(),
                'max': series.max(),
                'mean': round(series.mean(), 2),
                'median': round(series.median(), 2),
                'std': round(series.std(), 2),
                'skewness': round(series.skew(), 2),
                'zeros': (series == 0).sum(),
                'negatives': (series < 0).sum()
            })
        
        elif series.dtype == 'object':
            profile.update({
                'min_length': series.dropna().astype(str).str.len().min() if len(series.dropna()) > 0 else 0,
                'max_length': series.dropna().astype(str).str.len().max() if len(series.dropna()) > 0 else 0,
                'avg_length': round(series.dropna().astype(str).str.len().mean(), 2) if len(series.dropna()) > 0 else 0,
                'empty_strings': (series == '').sum(),
                'top_values': series.value_counts().head(5).to_dict()
            })
        
        return profile
    
    @staticmethod
    def profile_dataset(df: pd.DataFrame) -> Dict[str, Any]:
        """Generate comprehensive dataset profile."""
        profile = {
            'row_count': len(df),
            'column_count': len(df.columns),
            'memory_usage_mb': round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
            'columns': {}
        }
        
        for col in df.columns:
            profile['columns'][col] = DataProfiler.profile_column(df[col])
        
        # Calculate overall health
        total_cells = len(df) * len(df.columns)
        null_cells = df.isnull().sum().sum()
        profile['completeness_pct'] = round(((total_cells - null_cells) / total_cells) * 100, 2)
        
        # Duplicate rows
        profile['duplicate_rows'] = df.duplicated().sum()
        profile['duplicate_pct'] = round(profile['duplicate_rows'] / len(df) * 100, 2)
        
        return profile


# Global instances
quality_engine = DataQualityEngine()
data_profiler = DataProfiler()

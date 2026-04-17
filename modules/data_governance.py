"""
Data Governance Suite Module
Compliance, retention policies, data stewardship, and policy engine
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict
import json


class ComplianceStandard(Enum):
    """Compliance standards."""
    GDPR = "gdpr"
    HIPAA = "hipaa"
    SOC2 = "soc2"
    PCI_DSS = "pci_dss"
    CCPA = "ccpa"
    ISO27001 = "iso27001"


class DataClassification(Enum):
    """Data classification levels."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class RetentionAction(Enum):
    """Retention policy actions."""
    ARCHIVE = "archive"
    DELETE = "delete"
    ANONYMIZE = "anonymize"
    REVIEW = "review"


@dataclass
class RetentionPolicy:
    """Data retention policy."""
    policy_id: str
    name: str
    description: str
    data_classification: DataClassification
    retention_period_days: int
    action: RetentionAction
    grace_period_days: int = 30
    legal_hold: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    last_applied: Optional[datetime] = None


@dataclass
class DataSteward:
    """Data steward assignment."""
    steward_id: str
    name: str
    email: str
    domain: str
    datasets: List[str]
    responsibilities: List[str]
    assigned_at: datetime = field(default_factory=datetime.now)


@dataclass
class ComplianceRule:
    """Compliance rule definition."""
    rule_id: str
    standard: ComplianceStandard
    rule_name: str
    description: str
    check_type: str
    condition: Dict[str, Any]
    severity: str  # 'critical', 'high', 'medium', 'low'
    auto_remediate: bool = False
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ComplianceViolation:
    """Compliance violation record."""
    violation_id: str
    rule_id: str
    dataset_id: str
    column_name: Optional[str]
    violation_details: Dict[str, Any]
    severity: str
    detected_at: datetime
    remediated: bool = False
    remediated_at: Optional[datetime] = None


class RetentionPolicyManager:
    """Manage data retention policies."""
    
    def __init__(self):
        self.policies: Dict[str, RetentionPolicy] = {}
        self.retention_schedule: Dict[str, List[Dict]] = defaultdict(list)
        self.audit_log: List[Dict] = []
    
    def create_policy(self, name: str, description: str,
                     data_classification: DataClassification,
                     retention_period_days: int,
                     action: RetentionAction,
                     grace_period_days: int = 30) -> RetentionPolicy:
        """Create new retention policy."""
        policy = RetentionPolicy(
            policy_id=f"ret_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            name=name,
            description=description,
            data_classification=data_classification,
            retention_period_days=retention_period_days,
            action=action,
            grace_period_days=grace_period_days
        )
        
        self.policies[policy.policy_id] = policy
        return policy
    
    def apply_policy(self, policy_id: str, dataset_id: str,
                    data_created_at: datetime) -> Dict[str, Any]:
        """Apply retention policy to dataset."""
        policy = self.policies.get(policy_id)
        if not policy:
            return {'error': 'Policy not found'}
        
        # Calculate retention dates
        retention_end = data_created_at + timedelta(days=policy.retention_period_days)
        action_date = retention_end + timedelta(days=policy.grace_period_days)
        
        days_until_action = (action_date - datetime.now()).days
        
        status = 'active'
        if days_until_action < 0:
            status = 'overdue'
        elif days_until_action < 30:
            status = 'warning'
        
        schedule_entry = {
            'dataset_id': dataset_id,
            'policy_id': policy_id,
            'retention_end': retention_end,
            'action_date': action_date,
            'action': policy.action.value,
            'status': status,
            'days_remaining': max(days_until_action, 0)
        }
        
        self.retention_schedule[dataset_id].append(schedule_entry)
        
        # Log
        self.audit_log.append({
            'action': 'policy_applied',
            'policy_id': policy_id,
            'dataset_id': dataset_id,
            'timestamp': datetime.now()
        })
        
        return schedule_entry
    
    def get_retention_status(self, dataset_id: str) -> List[Dict]:
        """Get retention status for dataset."""
        return self.retention_schedule.get(dataset_id, [])
    
    def execute_retention_action(self, dataset_id: str,
                                policy_id: str) -> Dict[str, Any]:
        """Execute retention action for dataset."""
        policy = self.policies.get(policy_id)
        if not policy:
            return {'error': 'Policy not found'}
        
        # In real implementation, this would actually delete/archive data
        action_taken = policy.action.value
        
        self.audit_log.append({
            'action': f'retention_{action_taken}',
            'policy_id': policy_id,
            'dataset_id': dataset_id,
            'timestamp': datetime.now()
        })
        
        return {
            'dataset_id': dataset_id,
            'action': action_taken,
            'executed_at': datetime.now(),
            'status': 'completed'
        }
    
    def get_overdue_retentions(self) -> List[Dict]:
        """Get all overdue retention actions."""
        overdue = []
        
        for dataset_id, schedules in self.retention_schedule.items():
            for schedule in schedules:
                if schedule['status'] == 'overdue':
                    overdue.append({
                        'dataset_id': dataset_id,
                        'policy_id': schedule['policy_id'],
                        'days_overdue': abs(schedule['days_remaining']),
                        'required_action': schedule['action']
                    })
        
        return overdue


class DataStewardshipManager:
    """Manage data stewardship."""
    
    def __init__(self):
        self.stewards: Dict[str, DataSteward] = {}
        self.dataset_assignments: Dict[str, str] = {}  # dataset_id -> steward_id
        self.steward_activity: Dict[str, List[Dict]] = defaultdict(list)
    
    def assign_steward(self, name: str, email: str,
                      domain: str,
                      responsibilities: List[str]) -> DataSteward:
        """Assign data steward."""
        steward = DataSteward(
            steward_id=f"steward_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            name=name,
            email=email,
            domain=domain,
            datasets=[],
            responsibilities=responsibilities
        )
        
        self.stewards[steward.steward_id] = steward
        return steward
    
    def assign_dataset_to_steward(self, dataset_id: str,
                                 steward_id: str) -> bool:
        """Assign dataset to steward."""
        steward = self.stewards.get(steward_id)
        if not steward:
            return False
        
        steward.datasets.append(dataset_id)
        self.dataset_assignments[dataset_id] = steward_id
        
        self.steward_activity[steward_id].append({
            'action': 'dataset_assigned',
            'dataset_id': dataset_id,
            'timestamp': datetime.now()
        })
        
        return True
    
    def get_steward_for_dataset(self, dataset_id: str) -> Optional[DataSteward]:
        """Get steward for dataset."""
        steward_id = self.dataset_assignments.get(dataset_id)
        if steward_id:
            return self.stewards.get(steward_id)
        return None
    
    def get_steward_dashboard(self, steward_id: str) -> Dict[str, Any]:
        """Get steward's dashboard."""
        steward = self.stewards.get(steward_id)
        if not steward:
            return {}
        
        return {
            'steward_info': steward,
            'assigned_datasets': steward.datasets,
            'responsibilities': steward.responsibilities,
            'recent_activity': self.steward_activity[steward_id][-10:],
            'metrics': {
                'total_datasets': len(steward.datasets),
                'days_active': (datetime.now() - steward.assigned_at).days
            }
        }


class ComplianceEngine:
    """Compliance checking engine."""
    
    def __init__(self):
        self.rules: Dict[str, ComplianceRule] = {}
        self.violations: List[ComplianceViolation] = []
        self.compliance_reports: Dict[str, Dict] = {}
    
    def create_rule(self, standard: ComplianceStandard,
                   rule_name: str,
                   description: str,
                   check_type: str,
                   condition: Dict[str, Any],
                   severity: str = 'medium',
                   auto_remediate: bool = False) -> ComplianceRule:
        """Create compliance rule."""
        rule = ComplianceRule(
            rule_id=f"rule_{standard.value}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            standard=standard,
            rule_name=rule_name,
            description=description,
            check_type=check_type,
            condition=condition,
            severity=severity,
            auto_remediate=auto_remediate
        )
        
        self.rules[rule.rule_id] = rule
        return rule
    
    def check_compliance(self, df: pd.DataFrame,
                        dataset_id: str,
                        standard: ComplianceStandard = None) -> Dict[str, Any]:
        """Check dataset compliance."""
        violations = []
        checks_performed = 0
        
        # Filter rules by standard if specified
        rules_to_check = self.rules.values()
        if standard:
            rules_to_check = [r for r in rules_to_check if r.standard == standard]
        
        for rule in rules_to_check:
            checks_performed += 1
            violation = self._check_rule(df, dataset_id, rule)
            if violation:
                violations.append(violation)
                self.violations.append(violation)
                
                # Auto-remediate if enabled
                if rule.auto_remediate:
                    self._remediate_violation(violation, df)
        
        # Generate compliance score
        if checks_performed > 0:
            compliance_score = (checks_performed - len(violations)) / checks_performed
        else:
            compliance_score = 1.0
        
        report = {
            'dataset_id': dataset_id,
            'standard': standard.value if standard else 'all',
            'checks_performed': checks_performed,
            'violations_found': len(violations),
            'compliance_score': compliance_score,
            'violations': [self._violation_to_dict(v) for v in violations],
            'checked_at': datetime.now()
        }
        
        self.compliance_reports[f"{dataset_id}_{standard.value if standard else 'all'}"] = report
        
        return report
    
    def _check_rule(self, df: pd.DataFrame,
                   dataset_id: str,
                   rule: ComplianceRule) -> Optional[ComplianceViolation]:
        """Check single rule against dataset."""
        condition = rule.condition
        
        if rule.check_type == 'pii_detection':
            # Check for PII columns
            pii_keywords = ['ssn', 'email', 'phone', 'name', 'address']
            for col in df.columns:
                if any(kw in col.lower() for kw in pii_keywords):
                    # Check if column is properly protected
                    if not condition.get('encryption_enabled', False):
                        return ComplianceViolation(
                            violation_id=f"viol_{rule.rule_id}_{dataset_id}_{col}",
                            rule_id=rule.rule_id,
                            dataset_id=dataset_id,
                            column_name=col,
                            violation_details={'issue': 'PII column without encryption'},
                            severity=rule.severity,
                            detected_at=datetime.now()
                        )
        
        elif rule.check_type == 'data_retention':
            # Check retention compliance
            max_age_days = condition.get('max_age_days', 2555)  # 7 years default
            # This would check data age in real implementation
            pass
        
        elif rule.check_type == 'access_control':
            # Check access controls
            required_controls = condition.get('required_controls', [])
            # This would check access logs in real implementation
            pass
        
        return None
    
    def _remediate_violation(self, violation: ComplianceViolation,
                            df: pd.DataFrame):
        """Auto-remediate violation."""
        rule = self.rules.get(violation.rule_id)
        if not rule:
            return
        
        if rule.check_type == 'pii_detection' and violation.column_name:
            # Mask PII data
            df[violation.column_name] = '***'
        
        violation.remediated = True
        violation.remediated_at = datetime.now()
    
    def _violation_to_dict(self, violation: ComplianceViolation) -> Dict:
        """Convert violation to dictionary."""
        return {
            'violation_id': violation.violation_id,
            'rule_id': violation.rule_id,
            'dataset_id': violation.dataset_id,
            'column_name': violation.column_name,
            'violation_details': violation.violation_details,
            'severity': violation.severity,
            'detected_at': violation.detected_at,
            'remediated': violation.remediated
        }
    
    def generate_compliance_report(self,
                                  standard: ComplianceStandard = None) -> Dict[str, Any]:
        """Generate comprehensive compliance report."""
        violations_to_report = self.violations
        if standard:
            rules_for_standard = [r.rule_id for r in self.rules.values() 
                                if r.standard == standard]
            violations_to_report = [v for v in violations_to_report 
                                   if v.rule_id in rules_for_standard]
        
        by_severity = defaultdict(int)
        by_standard = defaultdict(int)
        
        for v in violations_to_report:
            by_severity[v.severity] += 1
            rule = self.rules.get(v.rule_id)
            if rule:
                by_standard[rule.standard.value] += 1
        
        return {
            'generated_at': datetime.now(),
            'total_violations': len(violations_to_report),
            'active_violations': len([v for v in violations_to_report if not v.remediated]),
            'remediated_violations': len([v for v in violations_to_report if v.remediated]),
            'by_severity': dict(by_severity),
            'by_standard': dict(by_standard),
            'recent_violations': [
                self._violation_to_dict(v) 
                for v in violations_to_report[-10:]
            ]
        }


class PolicyEngine:
    """Policy enforcement engine."""
    
    def __init__(self):
        self.policies: Dict[str, Dict] = {}
        self.policy_history: List[Dict] = []
        self.active_enforcements: Dict[str, Dict] = {}
    
    def define_policy(self, policy_name: str,
                     description: str,
                     condition: Dict[str, Any],
                     action: str,
                     scope: List[str]) -> str:
        """Define new policy."""
        policy_id = f"policy_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        self.policies[policy_id] = {
            'policy_id': policy_id,
            'name': policy_name,
            'description': description,
            'condition': condition,
            'action': action,
            'scope': scope,
            'created_at': datetime.now(),
            'active': True
        }
        
        return policy_id
    
    def enforce_policy(self, policy_id: str,
                      context: Dict[str, Any]) -> Dict[str, Any]:
        """Enforce policy in given context."""
        policy = self.policies.get(policy_id)
        if not policy or not policy.get('active'):
            return {'enforced': False, 'reason': 'Policy not found or inactive'}
        
        # Check if context matches policy scope
        if not self._matches_scope(context, policy['scope']):
            return {'enforced': False, 'reason': 'Context outside policy scope'}
        
        # Evaluate condition
        condition_met = self._evaluate_condition(policy['condition'], context)
        
        result = {
            'policy_id': policy_id,
            'enforced': True,
            'condition_met': condition_met,
            'action_taken': None,
            'timestamp': datetime.now()
        }
        
        if condition_met:
            # Execute action
            result['action_taken'] = policy['action']
            self._execute_action(policy['action'], context)
        
        self.policy_history.append(result)
        
        return result
    
    def _matches_scope(self, context: Dict,
                      scope: List[str]) -> bool:
        """Check if context matches policy scope."""
        dataset_id = context.get('dataset_id', '')
        return any(s in dataset_id for s in scope) or 'all' in scope
    
    def _evaluate_condition(self, condition: Dict,
                           context: Dict) -> bool:
        """Evaluate policy condition."""
        for key, expected_value in condition.items():
            actual_value = context.get(key)
            
            if isinstance(expected_value, dict):
                # Complex condition
                operator = expected_value.get('operator', 'eq')
                value = expected_value.get('value')
                
                if operator == 'eq' and actual_value != value:
                    return False
                elif operator == 'gt' and (actual_value is None or actual_value <= value):
                    return False
                elif operator == 'lt' and (actual_value is None or actual_value >= value):
                    return False
                elif operator == 'in' and actual_value not in value:
                    return False
            else:
                if actual_value != expected_value:
                    return False
        
        return True
    
    def _execute_action(self, action: str, context: Dict):
        """Execute policy action."""
        # Log action
        self.active_enforcements[context.get('dataset_id', 'unknown')] = {
            'action': action,
            'context': context,
            'timestamp': datetime.now()
        }


# Global instances
retention_manager = RetentionPolicyManager()
stewardship_manager = DataStewardshipManager()
compliance_engine = ComplianceEngine()
policy_engine = PolicyEngine()


# Convenience functions
def create_retention_policy(name: str,
                           classification: DataClassification,
                           retention_days: int,
                           action: RetentionAction) -> RetentionPolicy:
    """Quick function to create retention policy."""
    return retention_manager.create_policy(
        name, "", classification, retention_days, action
    )


def check_dataset_compliance(df: pd.DataFrame,
                            dataset_id: str,
                            standard: ComplianceStandard) -> Dict:
    """Quick function to check compliance."""
    return compliance_engine.check_compliance(df, dataset_id, standard)


def assign_data_steward(name: str, email: str,
                       domain: str) -> DataSteward:
    """Quick function to assign steward."""
    return stewardship_manager.assign_steward(
        name, email, domain,
        ['data_quality', 'access_management', 'compliance']
    )

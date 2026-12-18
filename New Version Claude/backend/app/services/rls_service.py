"""
Advanced Row-Level Security Module
Provides dynamic masking, RBAC, and audit trails for data access
"""
import pandas as pd
import hashlib
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from functools import wraps


class Role(Enum):
    """User roles for data access."""
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"
    DATA_SCIENTIST = "data_scientist"
    EXECUTIVE = "executive"
    EXTERNAL = "external"


class SensitivityLevel(Enum):
    """Data sensitivity levels."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass
class AccessPolicy:
    """Data access policy."""
    role: Role
    dataset_id: str
    allowed_columns: List[str]
    row_filter: Optional[str] = None  # SQL-like filter expression
    masking_rules: Dict[str, str] = field(default_factory=dict)
    max_rows: Optional[int] = None
    require_approval: bool = False


@dataclass
class DataAccessLog:
    """Audit log for data access."""
    user_id: str
    role: Role
    dataset_id: str
    action: str
    columns_accessed: List[str]
    rows_accessed: int
    query_filter: Optional[str]
    timestamp: datetime = field(default_factory=datetime.now)
    ip_address: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class MaskingRule:
    """Column masking rule."""
    column_pattern: str  # Regex or exact match
    mask_type: str  # 'full', 'partial', 'hash', 'random', 'null'
    visible_chars: int = 0  # For partial masking
    preserve_format: bool = True


class DataMasker:
    """Apply dynamic data masking."""
    
    MASKING_FUNCTIONS: Dict[str, Callable] = {
        'full': lambda x, chars: '***',
        'partial_email': lambda x, chars: DataMasker._mask_email(x),
        'partial_phone': lambda x, chars: DataMasker._mask_phone(x),
        'partial_credit_card': lambda x, chars: DataMasker._mask_credit_card(x),
        'hash': lambda x, chars: hashlib.sha256(str(x).encode()).hexdigest()[:8],
        'last_4': lambda x, chars: '****' + str(x)[-4:] if len(str(x)) > 4 else '****',
        'first_2': lambda x, chars: str(x)[:2] + '****' if len(str(x)) > 2 else '****',
        'age_range': lambda x, chars: DataMasker._to_age_range(x),
        'round_1000': lambda x, chars: round(float(x) / 1000) * 1000 if pd.notna(x) else x,
        'null': lambda x, chars: None
    }
    
    @staticmethod
    def _mask_email(email: str) -> str:
        """Mask email address."""
        if '@' not in str(email):
            return '***'
        parts = str(email).split('@')
        return parts[0][0] + '***@' + parts[1]
    
    @staticmethod
    def _mask_phone(phone: str) -> str:
        """Mask phone number."""
        digits = ''.join(c for c in str(phone) if c.isdigit())
        if len(digits) >= 4:
            return '***-***-' + digits[-4:]
        return '***'
    
    @staticmethod
    def _mask_credit_card(cc: str) -> str:
        """Mask credit card."""
        digits = ''.join(c for c in str(cc) if c.isdigit())
        if len(digits) >= 4:
            return '****-****-****-' + digits[-4:]
        return '****'
    
    @staticmethod
    def _to_age_range(age: Any) -> str:
        """Convert age to range."""
        try:
            age = int(age)
            ranges = [
                (0, 18, "0-18"),
                (19, 25, "19-25"),
                (26, 35, "26-35"),
                (36, 50, "36-50"),
                (51, 65, "51-65"),
                (66, 100, "65+")
            ]
            for min_age, max_age, label in ranges:
                if min_age <= age <= max_age:
                    return label
            return "Unknown"
        except:
            return "Unknown"
    
    def mask_dataframe(self, df: pd.DataFrame,
                      rules: List[MaskingRule]) -> pd.DataFrame:
        """Apply masking rules to DataFrame."""
        df_masked = df.copy()
        
        for rule in rules:
            matching_cols = self._find_matching_columns(df.columns, rule.column_pattern)
            
            for col in matching_cols:
                mask_func = self.MASKING_FUNCTIONS.get(rule.mask_type, self.MASKING_FUNCTIONS['full'])
                
                try:
                    df_masked[col] = df_masked[col].apply(
                        lambda x: mask_func(x, rule.visible_chars)
                    )
                except Exception as e:
                    print(f"Error masking column {col}: {e}")
        
        return df_masked
    
    def _find_matching_columns(self, columns: pd.Index, pattern: str) -> List[str]:
        """Find columns matching pattern."""
        import re
        
        try:
            regex = re.compile(pattern, re.IGNORECASE)
            return [col for col in columns if regex.search(col)]
        except:
            # Exact match fallback
            return [col for col in columns if pattern.lower() in col.lower()]


class AccessControlManager:
    """Manage row-level access control."""
    
    def __init__(self):
        self.policies: Dict[str, List[AccessPolicy]] = {}
        self.access_logs: List[DataAccessLog] = []
        self.masker = DataMasker()
        
        # Default masking rules by sensitivity
        self.default_rules: Dict[SensitivityLevel, List[MaskingRule]] = {
            SensitivityLevel.PUBLIC: [],
            SensitivityLevel.INTERNAL: [
                MaskingRule('email', 'partial_email'),
                MaskingRule('phone', 'partial_phone')
            ],
            SensitivityLevel.CONFIDENTIAL: [
                MaskingRule('email', 'partial_email'),
                MaskingRule('phone', 'partial_phone'),
                MaskingRule('ssn|social', 'last_4'),
                MaskingRule('salary|income', 'round_1000')
            ],
            SensitivityLevel.RESTRICTED: [
                MaskingRule('email', 'full'),
                MaskingRule('phone', 'full'),
                MaskingRule('name|first_name|last_name', 'first_2'),
                MaskingRule('ssn|social', 'full'),
                MaskingRule('credit_card|cc', 'partial_credit_card'),
                MaskingRule('salary|income|amount', 'round_1000'),
                MaskingRule('address|street', 'full')
            ]
        }
    
    def add_policy(self, policy: AccessPolicy):
        """Add access policy for role."""
        key = f"{policy.role.value}:{policy.dataset_id}"
        
        if key not in self.policies:
            self.policies[key] = []
        
        self.policies[key].append(policy)
    
    def check_access(self, user_id: str, role: Role,
                    dataset_id: str, action: str = "read") -> bool:
        """Check if user has access to dataset."""
        key = f"{role.value}:{dataset_id}"
        policies = self.policies.get(key, [])
        
        return len(policies) > 0
    
    def filter_dataframe(self, df: pd.DataFrame,
                        user_id: str,
                        role: Role,
                        dataset_id: str,
                        sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL) -> pd.DataFrame:
        """
        Filter and mask DataFrame based on user role.
        
        Returns:
            Filtered and masked DataFrame
        """
        # Get policies for user
        key = f"{role.value}:{dataset_id}"
        policies = self.policies.get(key, [])
        
        if not policies:
            # Default: no access
            self._log_access(user_id, role, dataset_id, "read", [], 0, None, False, "No policy found")
            raise PermissionError(f"No access policy for role {role.value} on dataset {dataset_id}")
        
        # Use most permissive policy (first one for now)
        policy = policies[0]
        
        # Filter columns
        available_cols = [c for c in df.columns if c in policy.allowed_columns]
        df_filtered = df[available_cols].copy()
        
        # Apply row filter if specified
        if policy.row_filter:
            try:
                df_filtered = df_filtered.query(policy.row_filter)
            except Exception as e:
                print(f"Row filter error: {e}")
        
        # Limit rows
        if policy.max_rows and len(df_filtered) > policy.max_rows:
            df_filtered = df_filtered.head(policy.max_rows)
        
        # Apply masking based on sensitivity
        masking_rules = self.default_rules.get(sensitivity, [])
        if policy.masking_rules:
            # Add custom masking rules
            for col, mask_type in policy.masking_rules.items():
                masking_rules.append(MaskingRule(col, mask_type))
        
        df_masked = self.masker.mask_dataframe(df_filtered, masking_rules)
        
        # Log access
        self._log_access(
            user_id=user_id,
            role=role,
            dataset_id=dataset_id,
            action="read",
            columns_accessed=list(df_masked.columns),
            rows_accessed=len(df_masked),
            query_filter=policy.row_filter
        )
        
        return df_masked
    
    def _log_access(self, user_id: str, role: Role, dataset_id: str,
                   action: str, columns_accessed: List[str],
                   rows_accessed: int, query_filter: Optional[str],
                   success: bool = True, error_message: Optional[str] = None):
        """Log data access."""
        log = DataAccessLog(
            user_id=user_id,
            role=role,
            dataset_id=dataset_id,
            action=action,
            columns_accessed=columns_accessed,
            rows_accessed=rows_accessed,
            query_filter=query_filter,
            success=success,
            error_message=error_message
        )
        
        self.access_logs.append(log)
    
    def get_audit_trail(self, user_id: str = None,
                       dataset_id: str = None,
                       hours: int = 24) -> List[DataAccessLog]:
        """Get audit trail."""
        from datetime import timedelta
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        logs = [log for log in self.access_logs if log.timestamp > cutoff]
        
        if user_id:
            logs = [log for log in logs if log.user_id == user_id]
        
        if dataset_id:
            logs = [log for log in logs if log.dataset_id == dataset_id]
        
        return logs
    
    def get_access_summary(self, dataset_id: str = None) -> Dict[str, Any]:
        """Get access summary statistics."""
        logs = self.access_logs
        
        if dataset_id:
            logs = [log for log in logs if log.dataset_id == dataset_id]
        
        if not logs:
            return {"message": "No access logs"}
        
        # Calculate statistics
        by_role = {}
        by_user = {}
        
        for log in logs:
            role_key = log.role.value
            by_role[role_key] = by_role.get(role_key, 0) + 1
            
            by_user[log.user_id] = by_user.get(log.user_id, 0) + 1
        
        return {
            "total_accesses": len(logs),
            "unique_users": len(by_user),
            "by_role": by_role,
            "top_users": sorted(by_user.items(), key=lambda x: x[1], reverse=True)[:5],
            "failed_accesses": len([log for log in logs if not log.success])
        }


class RBACManager:
    """Role-Based Access Control manager."""
    
    def __init__(self):
        self.user_roles: Dict[str, Role] = {}
        self.role_hierarchy = {
            Role.ADMIN: [Role.ANALYST, Role.DATA_SCIENTIST, Role.VIEWER, Role.EXECUTIVE, Role.EXTERNAL],
            Role.DATA_SCIENTIST: [Role.ANALYST, Role.VIEWER],
            Role.ANALYST: [Role.VIEWER],
            Role.EXECUTIVE: [Role.VIEWER],
            Role.VIEWER: [],
            Role.EXTERNAL: []
        }
    
    def assign_role(self, user_id: str, role: Role):
        """Assign role to user."""
        self.user_roles[user_id] = role
    
    def get_user_role(self, user_id: str) -> Optional[Role]:
        """Get user role."""
        return self.user_roles.get(user_id)
    
    def check_permission(self, user_id: str, required_role: Role) -> bool:
        """Check if user has required permission."""
        user_role = self.get_user_role(user_id)
        
        if not user_role:
            return False
        
        if user_role == required_role:
            return True
        
        # Check hierarchy
        inherited_roles = self.role_hierarchy.get(user_role, [])
        return required_role in inherited_roles
    
    def get_inherited_roles(self, role: Role) -> List[Role]:
        """Get all roles inherited from given role."""
        return self.role_hierarchy.get(role, [])


class SecureDataFrame:
    """Wrapper for DataFrame with security controls."""
    
    def __init__(self, df: pd.DataFrame, dataset_id: str,
                 sensitivity: SensitivityLevel,
                 access_manager: AccessControlManager):
        self._df = df
        self.dataset_id = dataset_id
        self.sensitivity = sensitivity
        self.access_manager = access_manager
    
    def access(self, user_id: str, role: Role) -> pd.DataFrame:
        """Get DataFrame with access control applied."""
        return self.access_manager.filter_dataframe(
            self._df, user_id, role, self.dataset_id, self.sensitivity
        )
    
    def get_schema(self, user_id: str, role: Role) -> Dict[str, str]:
        """Get schema with access control."""
        df = self.access(user_id, role)
        return {col: str(df[col].dtype) for col in df.columns}
    
    def get_sample(self, user_id: str, role: Role, n: int = 5) -> pd.DataFrame:
        """Get sample with access control."""
        df = self.access(user_id, role)
        return df.head(n)


# Global instances
access_manager = AccessControlManager()
rbac_manager = RBACManager()


# Decorator for secure access
def secure_access(dataset_id: str, sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL):
    """Decorator to enforce secure data access."""
    def decorator(func):
        @wraps(func)
        def wrapper(user_id: str, role: Role, *args, **kwargs):
            if not access_manager.check_access(user_id, role, dataset_id):
                raise PermissionError(f"Access denied for {user_id} on {dataset_id}")
            
            return func(user_id, role, *args, **kwargs)
        return wrapper
    return decorator


# Convenience functions
def setup_role_access(role: Role, dataset_id: str,
                     allowed_columns: List[str],
                     row_filter: str = None):
    """Quick function to setup role access."""
    policy = AccessPolicy(
        role=role,
        dataset_id=dataset_id,
        allowed_columns=allowed_columns,
        row_filter=row_filter
    )
    access_manager.add_policy(policy)


def secure_view(df: pd.DataFrame, user_id: str, role: Role,
               dataset_id: str,
               sensitivity: str = "internal") -> pd.DataFrame:
    """Quick function to get secure view of data."""
    sens = SensitivityLevel(sensitivity)
    return access_manager.filter_dataframe(df, user_id, role, dataset_id, sens)


def audit_report(dataset_id: str = None, hours: int = 24) -> Dict:
    """Quick function to get audit report."""
    return access_manager.get_access_summary(dataset_id)

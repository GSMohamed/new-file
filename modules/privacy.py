"""
PII Detection & Data Privacy Module
Provides PII detection, masking, and GDPR compliance tools
"""
import re
import hashlib
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import random
import string


class PIICategory(Enum):
    """Categories of PII data."""
    PERSONAL = "personal"
    FINANCIAL = "financial"
    HEALTH = "health"
    CONTACT = "contact"
    LOCATION = "location"
    IDENTIFICATION = "identification"
    BIOMETRIC = "biometric"
    ONLINE = "online"


class SensitivityLevel(Enum):
    """Data sensitivity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PIIFinding:
    """Detected PII information."""
    column: str
    pii_type: str
    category: PIICategory
    sensitivity: SensitivityLevel
    sample_values: List[str] = field(default_factory=list)
    detection_method: str = ""
    confidence: float = 0.0
    row_indices: List[int] = field(default_factory=list)


@dataclass
class PrivacyReport:
    """Privacy analysis report."""
    dataset_name: str
    total_columns: int
    pii_columns: int
    total_rows: int
    rows_with_pii: int
    findings: List[PIIFinding]
    risk_score: float
    recommendations: List[str]
    generated_at: datetime = field(default_factory=datetime.now)


class PIIPatterns:
    """Regex patterns for PII detection."""
    
    PATTERNS = {
        # Contact
        'email': {
            'pattern': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'category': PIICategory.CONTACT,
            'sensitivity': SensitivityLevel.MEDIUM
        },
        'phone': {
            'pattern': r'\b(?:\+?\d{1,3}[-.]?)?\(?\d{3}\)?[-.]?\d{3}[-.]?\d{4}\b',
            'category': PIICategory.CONTACT,
            'sensitivity': SensitivityLevel.MEDIUM
        },
        
        # Identification
        'ssn': {
            'pattern': r'\b\d{3}[-.]?\d{2}[-.]?\d{4}\b',
            'category': PIICategory.IDENTIFICATION,
            'sensitivity': SensitivityLevel.CRITICAL
        },
        'credit_card': {
            'pattern': r'\b(?:\d{4}[-.]?){3}\d{4}\b',
            'category': PIICategory.FINANCIAL,
            'sensitivity': SensitivityLevel.CRITICAL
        },
        'passport': {
            'pattern': r'\b[A-Z]{1,2}\d{6,9}\b',
            'category': PIICategory.IDENTIFICATION,
            'sensitivity': SensitivityLevel.HIGH
        },
        
        # Online
        'ip_address': {
            'pattern': r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
            'category': PIICategory.ONLINE,
            'sensitivity': SensitivityLevel.LOW
        },
        
        # Financial
        'bank_account': {
            'pattern': r'\b\d{8,17}\b',
            'category': PIICategory.FINANCIAL,
            'sensitivity': SensitivityLevel.HIGH
        },
        'routing_number': {
            'pattern': r'\b0[0-9]{8,9}\b',
            'category': PIICategory.FINANCIAL,
            'sensitivity': SensitivityLevel.HIGH
        }
    }
    
    # Column name patterns
    COLUMN_PATTERNS = {
        'email': ['email', 'e-mail', 'mail', 'mail_address'],
        'phone': ['phone', 'mobile', 'cell', 'tel', 'telephone', 'fax'],
        'ssn': ['ssn', 'social', 'social_security', 'national_id', 'tax_id'],
        'name': ['first_name', 'last_name', 'full_name', 'given_name', 'family_name', 'person_name'],
        'address': ['address', 'street', 'city', 'zip', 'postal', 'location', 'residence'],
        'dob': ['birth', 'dob', 'date_of_birth', 'birthdate'],
        'credit_card': ['credit', 'card', 'cc', 'payment', 'cc_num'],
        'ip': ['ip', 'ip_address', 'client_ip'],
        'bank': ['bank', 'account', 'routing', 'iban', 'swift']
    }


class PIIDetector:
    """Detect PII in datasets."""
    
    def __init__(self):
        self.patterns = PIIPatterns()
    
    def scan_dataframe(self, df: pd.DataFrame, 
                      dataset_name: str = "dataset") -> PrivacyReport:
        """
        Scan DataFrame for PII.
        
        Returns:
            PrivacyReport with all findings
        """
        findings = []
        rows_with_pii = set()
        
        for column in df.columns:
            column_findings = self._scan_column(df, column)
            findings.extend(column_findings)
            
            for finding in column_findings:
                rows_with_pii.update(finding.row_indices)
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(findings, len(df), len(df.columns))
        
        # Generate recommendations
        recommendations = self._generate_recommendations(findings)
        
        return PrivacyReport(
            dataset_name=dataset_name,
            total_columns=len(df.columns),
            pii_columns=len(set(f.column for f in findings)),
            total_rows=len(df),
            rows_with_pii=len(rows_with_pii),
            findings=findings,
            risk_score=risk_score,
            recommendations=recommendations
        )
    
    def _scan_column(self, df: pd.DataFrame, column: str) -> List[PIIFinding]:
        """Scan a single column for PII."""
        findings = []
        column_lower = column.lower()
        
        # Check column name patterns
        for pii_type, name_patterns in self.patterns.COLUMN_PATTERNS.items():
            if any(pattern in column_lower for pattern in name_patterns):
                # Verify by sampling data
                sample = df[column].dropna().astype(str).head(20)
                matches = self._verify_pattern(sample, pii_type)
                
                if matches > 0:
                    pattern_info = self.patterns.PATTERNS.get(pii_type, {})
                    
                    finding = PIIFinding(
                        column=column,
                        pii_type=pii_type,
                        category=pattern_info.get('category', PIICategory.PERSONAL),
                        sensitivity=pattern_info.get('sensitivity', SensitivityLevel.MEDIUM),
                        sample_values=sample.head(3).tolist(),
                        detection_method='column_name',
                        confidence=min(matches / len(sample), 1.0),
                        row_indices=[]
                    )
                    findings.append(finding)
        
        # Scan data patterns
        for pii_type, pattern_info in self.patterns.PATTERNS.items():
            # Skip if already found by column name
            if any(f.pii_type == pii_type for f in findings):
                continue
            
            sample = df[column].dropna().astype(str)
            if len(sample) == 0:
                continue
            
            # Check first 100 non-null values
            check_sample = sample.head(100)
            matches = 0
            match_indices = []
            
            pattern = pattern_info['pattern']
            for idx, value in check_sample.items():
                if re.search(pattern, str(value)):
                    matches += 1
                    match_indices.append(idx)
            
            if matches > 0:
                confidence = matches / len(check_sample)
                
                # Only report if confidence is high enough
                if confidence > 0.3:
                    finding = PIIFinding(
                        column=column,
                        pii_type=pii_type,
                        category=pattern_info['category'],
                        sensitivity=pattern_info['sensitivity'],
                        sample_values=check_sample.head(3).tolist(),
                        detection_method='pattern_match',
                        confidence=confidence,
                        row_indices=match_indices[:10]
                    )
                    findings.append(finding)
        
        return findings
    
    def _verify_pattern(self, sample: pd.Series, pii_type: str) -> int:
        """Verify pattern matches in sample."""
        pattern_info = self.patterns.PATTERNS.get(pii_type)
        if not pattern_info:
            return 0
        
        pattern = pattern_info['pattern']
        matches = sum(1 for value in sample if re.search(pattern, str(value)))
        return matches
    
    def _calculate_risk_score(self, findings: List[PIIFinding],
                           total_rows: int, total_columns: int) -> float:
        """Calculate overall privacy risk score (0-100)."""
        if not findings:
            return 0.0
        
        sensitivity_weights = {
            SensitivityLevel.LOW: 1,
            SensitivityLevel.MEDIUM: 3,
            SensitivityLevel.HIGH: 5,
            SensitivityLevel.CRITICAL: 10
        }
        
        total_weight = sum(
            sensitivity_weights.get(f.sensitivity, 1) * f.confidence
            for f in findings
        )
        
        # Normalize by number of columns
        risk_score = min(100, (total_weight / total_columns) * 20)
        
        return round(risk_score, 2)
    
    def _generate_recommendations(self, findings: List[PIIFinding]) -> List[str]:
        """Generate privacy recommendations."""
        recommendations = []
        
        # Check for critical PII
        critical_types = [f for f in findings if f.sensitivity == SensitivityLevel.CRITICAL]
        if critical_types:
            recommendations.append(
                f"CRITICAL: Found {len(critical_types)} column(s) with critical PII (SSN, Credit Cards). "
                "Immediate masking or encryption required."
            )
        
        # Check for high sensitivity
        high_types = [f for f in findings if f.sensitivity == SensitivityLevel.HIGH]
        if high_types:
            recommendations.append(
                f"HIGH: {len(high_types)} column(s) contain sensitive data. Consider data anonymization."
            )
        
        # Check for personal identifiers
        personal = [f for f in findings if f.category == PIICategory.PERSONAL]
        if personal:
            recommendations.append(
                f"Found personal identifiers in {len(personal)} column(s). Ensure GDPR compliance."
            )
        
        # General recommendations
        recommendations.extend([
            "Implement data retention policies",
            "Use data masking for non-production environments",
            "Enable audit logging for PII access",
            "Consider differential privacy for analytics"
        ])
        
        return recommendations


class DataMasker:
    """Mask PII data for privacy protection."""
    
    @staticmethod
    def mask_email(email: str, mask_char: str = '*') -> str:
        """Mask email address."""
        if '@' not in email:
            return email
        
        local, domain = email.split('@')
        masked_local = local[0] + mask_char * (len(local) - 2) + local[-1] if len(local) > 2 else local
        return f"{masked_local}@{domain}"
    
    @staticmethod
    def mask_phone(phone: str, mask_char: str = '*') -> str:
        """Mask phone number."""
        digits = re.sub(r'\D', '', phone)
        if len(digits) >= 4:
            return mask_char * (len(digits) - 4) + digits[-4:]
        return mask_char * len(digits)
    
    @staticmethod
    def mask_ssn(ssn: str, mask_char: str = '*') -> str:
        """Mask SSN."""
        digits = re.sub(r'\D', '', ssn)
        if len(digits) == 9:
            return mask_char * 6 + digits[-4:]
        return mask_char * len(digits)
    
    @staticmethod
    def mask_credit_card(cc: str, mask_char: str = '*') -> str:
        """Mask credit card."""
        digits = re.sub(r'\D', '', cc)
        if len(digits) >= 4:
            return mask_char * (len(digits) - 4) + digits[-4:]
        return mask_char * len(digits)
    
    @staticmethod
    def mask_name(name: str, mask_char: str = '*') -> str:
        """Mask name."""
        parts = name.split()
        masked_parts = []
        for part in parts:
            if len(part) > 2:
                masked = part[0] + mask_char * (len(part) - 2) + part[-1]
            else:
                masked = part
            masked_parts.append(masked)
        return ' '.join(masked_parts)
    
    @staticmethod
    def hash_value(value: str, salt: str = "") -> str:
        """Hash value for pseudonymization."""
        return hashlib.sha256(f"{value}{salt}".encode()).hexdigest()[:16]
    
    @staticmethod
    def generate_fake_value(pii_type: str, original: str = None) -> str:
        """Generate fake replacement value."""
        if pii_type == 'email':
            domains = ['example.com', 'test.com', 'demo.org']
            return f"user{random.randint(1000, 9999)}@{random.choice(domains)}"
        
        elif pii_type == 'phone':
            return f"555-{random.randint(1000, 9999)}"
        
        elif pii_type == 'ssn':
            return f"XXX-XX-{random.randint(1000, 9999)}"
        
        elif pii_type == 'name':
            first_names = ['John', 'Jane', 'Bob', 'Alice', 'Charlie']
            last_names = ['Smith', 'Jones', 'Brown', 'Wilson', 'Taylor']
            return f"{random.choice(first_names)} {random.choice(last_names)}"
        
        elif pii_type == 'credit_card':
            return f"****-****-****-{random.randint(1000, 9999)}"
        
        return "REDACTED"
    
    @classmethod
    def mask_dataframe(cls, df: pd.DataFrame, 
                      findings: List[PIIFinding],
                      method: str = 'mask') -> pd.DataFrame:
        """
        Mask PII in DataFrame.
        
        Args:
            df: DataFrame to mask
            findings: PII findings from detector
            method: 'mask', 'hash', 'fake', or 'redact'
        """
        df_masked = df.copy()
        
        for finding in findings:
            column = finding.column
            pii_type = finding.pii_type
            
            if method == 'mask':
                mask_func = cls._get_mask_function(pii_type)
                df_masked[column] = df_masked[column].astype(str).apply(mask_func)
            
            elif method == 'hash':
                df_masked[column] = df_masked[column].astype(str).apply(cls.hash_value)
            
            elif method == 'fake':
                df_masked[column] = df_masked[column].apply(
                    lambda x: cls.generate_fake_value(pii_type, x)
                )
            
            elif method == 'redact':
                df_masked[column] = '[REDACTED]'
        
        return df_masked
    
    @classmethod
    def _get_mask_function(cls, pii_type: str) -> callable:
        """Get appropriate mask function for PII type."""
        mask_functions = {
            'email': cls.mask_email,
            'phone': cls.mask_phone,
            'ssn': cls.mask_ssn,
            'credit_card': cls.mask_credit_card,
            'name': cls.mask_name
        }
        
        return mask_functions.get(pii_type, lambda x: '*' * len(str(x)))


class GDPRCompliance:
    """GDPR compliance utilities."""
    
    @staticmethod
    def generate_consent_record(user_id: str, purpose: str,
                               data_types: List[str]) -> Dict:
        """Generate GDPR consent record."""
        return {
            'user_id': user_id,
            'purpose': purpose,
            'data_types': data_types,
            'consent_given': True,
            'timestamp': datetime.now().isoformat(),
            'version': '1.0',
            'withdrawal_method': 'contact privacy@company.com'
        }
    
    @staticmethod
    def create_data_processing_record(activity: str, purpose: str,
                                     data_subjects: str,
                                     retention_period: int) -> Dict:
        """Create data processing activity record."""
        return {
            'activity': activity,
            'purpose': purpose,
            'data_subjects': data_subjects,
            'retention_days': retention_period,
            'legal_basis': 'legitimate_interest',
            'created_at': datetime.now().isoformat(),
            'dpia_required': False
        }
    
    @staticmethod
    def anonymize_dataset(df: pd.DataFrame, 
                         identifier_columns: List[str]) -> pd.DataFrame:
        """Anonymize dataset by removing identifiers."""
        df_anon = df.copy()
        
        # Remove direct identifiers
        for col in identifier_columns:
            if col in df_anon.columns:
                df_anon[col] = df_anon[col].apply(
                    lambda x: hashlib.sha256(str(x).encode()).hexdigest()[:12]
                )
        
        # Perturb quasi-identifiers (dates)
        for col in df_anon.columns:
            if 'date' in col.lower():
                # Add random noise to dates (± 7 days)
                df_anon[col] = pd.to_datetime(df_anon[col], errors='coerce')
                df_anon[col] = df_anon[col] + pd.to_timedelta(
                    np.random.randint(-7, 8, len(df_anon)), unit='D'
                )
        
        return df_anon


# Global instances
pii_detector = PIIDetector()
data_masker = DataMasker()
gdpr_compliance = GDPRCompliance()

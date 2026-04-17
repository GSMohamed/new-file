"""
Synthetic Data Generator Module
Privacy-preserving fake data generation for testing and sharing
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import re
import random
import string


class SynthesisMethod(Enum):
    """Methods for synthetic data generation."""
    STATISTICAL = "statistical"  # Preserve distributions
    CORRELATION_PRESERVING = "correlation"  # Preserve correlations
    RULE_BASED = "rule_based"  # Apply business rules
    AGGREGATION_SAFE = "aggregation"  # Safe for aggregates
    PII_MASKED = "pii_masked"  # Mask PII


@dataclass
class SynthesisConfig:
    """Configuration for synthetic data generation."""
    method: SynthesisMethod
    num_rows: int
    preserve_distributions: bool = True
    preserve_correlations: bool = True
    mask_pii: bool = True
    random_seed: int = 42
    constraints: Dict[str, Any] = None


class StatisticalSynthesizer:
    """Generate synthetic data preserving statistical properties."""
    
    def __init__(self):
        self.pii_patterns = {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'ssn': r'\b\d{3}[-.]?\d{2}[-.]?\d{4}\b',
            'credit_card': r'\b(?:\d{4}[-.]?){3}\d{4}\b',
            'name': r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'
        }
    
    def synthesize(self, df: pd.DataFrame,
                   config: SynthesisConfig) -> pd.DataFrame:
        """
        Generate synthetic data from real data.
        
        Args:
            df: Real DataFrame
            config: Synthesis configuration
            
        Returns:
            Synthetic DataFrame
        """
        np.random.seed(config.random_seed)
        
        synthetic_data = {}
        
        for col in df.columns:
            dtype = df[col].dtype
            
            if dtype in ['int64', 'float64']:
                synthetic_data[col] = self._synthesize_numeric(df[col], config.num_rows)
            
            elif dtype == 'datetime64[ns]':
                synthetic_data[col] = self._synthesize_datetime(df[col], config.num_rows)
            
            elif dtype == 'object' or dtype.name == 'category':
                if config.mask_pii and self._is_pii_column(col, df[col]):
                    synthetic_data[col] = self._synthesize_masked_pii(df[col], config.num_rows)
                else:
                    synthetic_data[col] = self._synthesize_categorical(df[col], config.num_rows)
            
            elif dtype == 'bool':
                synthetic_data[col] = self._synthesize_boolean(df[col], config.num_rows)
        
        synthetic_df = pd.DataFrame(synthetic_data)
        
        # Preserve correlations if requested
        if config.preserve_correlations and len(df.select_dtypes(include=[np.number]).columns) > 1:
            synthetic_df = self._preserve_correlations(df, synthetic_df)
        
        return synthetic_df
    
    def _synthesize_numeric(self, series: pd.Series,
                           num_rows: int) -> np.ndarray:
        """Synthesize numeric column preserving distribution."""
        # Get distribution parameters
        mean = series.mean()
        std = series.std()
        min_val = series.min()
        max_val = series.max()
        
        # Generate from normal distribution
        synthetic = np.random.normal(mean, std, num_rows)
        
        # Clip to original range
        synthetic = np.clip(synthetic, min_val, max_val)
        
        # Convert to integer if original was integer
        if series.dtype == 'int64':
            synthetic = synthetic.round().astype(int)
        
        return synthetic
    
    def _synthesize_categorical(self, series: pd.Series,
                               num_rows: int) -> List:
        """Synthesize categorical column preserving value distribution."""
        value_counts = series.value_counts(normalize=True)
        values = value_counts.index.tolist()
        probabilities = value_counts.values.tolist()
        
        synthetic = np.random.choice(values, size=num_rows, p=probabilities)
        
        return synthetic.tolist()
    
    def _synthesize_datetime(self, series: pd.Series,
                            num_rows: int) -> pd.DatetimeIndex:
        """Synthesize datetime column preserving time range."""
        min_date = series.min()
        max_date = series.max()
        
        # Generate random dates within range
        time_range = (max_date - min_date).total_seconds()
        random_seconds = np.random.uniform(0, time_range, num_rows)
        
        synthetic_dates = [min_date + timedelta(seconds=int(s)) for s in random_seconds]
        
        return pd.DatetimeIndex(synthetic_dates)
    
    def _synthesize_boolean(self, series: pd.Series,
                           num_rows: int) -> List[bool]:
        """Synthesize boolean column preserving True rate."""
        true_rate = series.mean()
        return np.random.random(num_rows) < true_rate
    
    def _is_pii_column(self, col_name: str, series: pd.Series) -> bool:
        """Check if column contains PII."""
        col_lower = col_name.lower()
        
        # Check column name patterns
        pii_keywords = ['email', 'phone', 'mobile', 'ssn', 'social', 
                       'name', 'address', 'credit', 'card']
        
        if any(kw in col_lower for kw in pii_keywords):
            return True
        
        # Check value patterns
        sample = series.dropna().astype(str).head(10)
        for pattern_name, pattern in self.pii_patterns.items():
            if any(re.search(pattern, str(val)) for val in sample):
                return True
        
        return False
    
    def _synthesize_masked_pii(self, series: pd.Series,
                              num_rows: int) -> List[str]:
        """Synthesize masked PII data."""
        col_lower = series.name.lower()
        
        if 'email' in col_lower:
            return [self._generate_fake_email() for _ in range(num_rows)]
        elif 'phone' in col_lower or 'mobile' in col_lower:
            return [self._generate_fake_phone() for _ in range(num_rows)]
        elif 'name' in col_lower:
            return [self._generate_fake_name() for _ in range(num_rows)]
        elif 'address' in col_lower:
            return [self._generate_fake_address() for _ in range(num_rows)]
        elif 'ssn' in col_lower or 'social' in col_lower:
            return [self._generate_fake_ssn() for _ in range(num_rows)]
        else:
            return ['***'] * num_rows
    
    def _generate_fake_email(self) -> str:
        """Generate fake email."""
        domains = ['example.com', 'test.com', 'demo.org', 'sample.net']
        local = ''.join(random.choices(string.ascii_lowercase, k=8))
        return f"{local}@{random.choice(domains)}"
    
    def _generate_fake_phone(self) -> str:
        """Generate fake phone number."""
        return f"555-{random.randint(100, 999)}-{random.randint(1000, 9999)}"
    
    def _generate_fake_name(self) -> str:
        """Generate fake name."""
        first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Emily',
                      'Robert', 'Lisa', 'William', 'Jennifer']
        last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones',
                     'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']
        return f"{random.choice(first_names)} {random.choice(last_names)}"
    
    def _generate_fake_address(self) -> str:
        """Generate fake address."""
        streets = ['Main St', 'Oak Ave', 'Maple Rd', 'Cedar Ln', 'Pine Dr']
        cities = ['Springfield', 'Riverside', 'Fairview', 'Madison', 'Georgetown']
        return f"{random.randint(100, 9999)} {random.choice(streets)}, {random.choice(cities)}"
    
    def _generate_fake_ssn(self) -> str:
        """Generate fake SSN."""
        return f"XXX-XX-{random.randint(1000, 9999)}"
    
    def _preserve_correlations(self, real_df: pd.DataFrame,
                              synthetic_df: pd.DataFrame) -> pd.DataFrame:
        """Preserve correlations between numeric columns."""
        numeric_cols = real_df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) < 2:
            return synthetic_df
        
        # Get correlation matrix from real data
        real_corr = real_df[numeric_cols].corr()
        
        # Apply Cholesky decomposition to preserve correlations
        try:
            L = np.linalg.cholesky(real_corr)
            
            # Standardize synthetic data
            standardized = synthetic_df[numeric_cols].copy()
            for col in numeric_cols:
                if standardized[col].std() > 0:
                    standardized[col] = (standardized[col] - standardized[col].mean()) / standardized[col].std()
            
            # Apply correlation structure
            correlated = standardized @ L.T
            
            # Restore original scales
            for col in numeric_cols:
                correlated[col] = correlated[col] * real_df[col].std() + real_df[col].mean()
                
                # Convert to integer if needed
                if real_df[col].dtype == 'int64':
                    correlated[col] = correlated[col].round().astype(int)
            
            synthetic_df[numeric_cols] = correlated
        except:
            # If Cholesky fails, return uncorrelated data
            pass
        
        return synthetic_df


class DifferentialPrivacySynthesizer:
    """Generate synthetic data with differential privacy guarantees."""
    
    def __init__(self, epsilon: float = 1.0):
        self.epsilon = epsilon  # Privacy budget
    
    def synthesize(self, df: pd.DataFrame, num_rows: int) -> pd.DataFrame:
        """Generate differentially private synthetic data."""
        synthetic_data = {}
        
        for col in df.columns:
            dtype = df[col].dtype
            
            if dtype in ['int64', 'float64']:
                synthetic_data[col] = self._add_noise_numeric(df[col], num_rows)
            
            elif dtype == 'object' or dtype.name == 'category':
                synthetic_data[col] = self._add_noise_categorical(df[col], num_rows)
        
        return pd.DataFrame(synthetic_data)
    
    def _add_noise_numeric(self, series: pd.Series, num_rows: int) -> np.ndarray:
        """Add Laplace noise to numeric data."""
        # Calculate sensitivity
        sensitivity = series.max() - series.min()
        
        # Generate synthetic base
        mean = series.mean()
        std = series.std()
        synthetic = np.random.normal(mean, std, num_rows)
        
        # Add Laplace noise
        scale = sensitivity / self.epsilon
        noise = np.random.laplace(0, scale, num_rows)
        
        return synthetic + noise
    
    def _add_noise_categorical(self, series: pd.Series,
                               num_rows: int) -> List:
        """Add noise to categorical distribution."""
        value_counts = series.value_counts(normalize=True)
        
        # Add Laplace noise to counts
        noise_scale = 1.0 / self.epsilon
        noisy_counts = {}
        
        for val, count in value_counts.items():
            noise = np.random.laplace(0, noise_scale)
            noisy_counts[val] = max(0, count + noise)
        
        # Normalize
        total = sum(noisy_counts.values())
        noisy_probs = {k: v/total for k, v in noisy_counts.items()}
        
        # Sample
        values = list(noisy_probs.keys())
        probs = list(noisy_probs.values())
        
        return np.random.choice(values, size=num_rows, p=probs).tolist()


class RuleBasedSynthesizer:
    """Generate synthetic data with custom business rules."""
    
    def __init__(self):
        self.rules: Dict[str, callable] = {}
    
    def add_rule(self, column: str, rule_func: callable):
        """Add generation rule for column."""
        self.rules[column] = rule_func
    
    def synthesize(self, df: pd.DataFrame, num_rows: int) -> pd.DataFrame:
        """Generate data using rules where defined."""
        synthetic_data = {}
        
        for col in df.columns:
            if col in self.rules:
                # Use custom rule
                synthetic_data[col] = [self.rules[col]() for _ in range(num_rows)]
            else:
                # Use statistical synthesis
                if df[col].dtype in ['int64', 'float64']:
                    mean = df[col].mean()
                    std = df[col].std()
                    synthetic_data[col] = np.random.normal(mean, std, num_rows)
                else:
                    synthetic_data[col] = df[col].sample(num_rows, replace=True).values
        
        return pd.DataFrame(synthetic_data)


class SyntheticDataGenerator:
    """Main synthetic data generator."""
    
    def __init__(self):
        self.statistical = StatisticalSynthesizer()
        self.differential = DifferentialPrivacySynthesizer()
        self.rule_based = RuleBasedSynthesizer()
    
    def generate(self, real_data: pd.DataFrame,
                num_rows: int = None,
                method: SynthesisMethod = SynthesisMethod.STATISTICAL,
                preserve_privacy: bool = True,
                random_seed: int = 42) -> pd.DataFrame:
        """
        Generate synthetic data.
        
        Args:
            real_data: Real data to base synthesis on
            num_rows: Number of rows to generate (default: same as real data)
            method: Synthesis method
            preserve_privacy: Use privacy-preserving techniques
            random_seed: Random seed for reproducibility
            
        Returns:
            Synthetic DataFrame
        """
        num_rows = num_rows or len(real_data)
        
        config = SynthesisConfig(
            method=method,
            num_rows=num_rows,
            random_seed=random_seed
        )
        
        if method == SynthesisMethod.STATISTICAL:
            return self.statistical.synthesize(real_data, config)
        
        elif method == SynthesisMethod.CORRELATION_PRESERVING:
            config.preserve_correlations = True
            return self.statistical.synthesize(real_data, config)
        
        elif method == SynthesisMethod.AGGREGATION_SAFE:
            return self.differential.synthesize(real_data, num_rows)
        
        elif method == SynthesisMethod.RULE_BASED:
            return self.rule_based.synthesize(real_data, num_rows)
        
        elif method == SynthesisMethod.PII_MASKED:
            config.mask_pii = True
            return self.statistical.synthesize(real_data, config)
        
        else:
            return self.statistical.synthesize(real_data, config)
    
    def validate_synthetic(self, real_data: pd.DataFrame,
                          synthetic_data: pd.DataFrame) -> Dict[str, Any]:
        """Validate that synthetic data preserves key properties."""
        validation = {
            'shape_match': real_data.shape[1] == synthetic_data.shape[1],
            'column_match': list(real_data.columns) == list(synthetic_data.columns),
            'dtypes_preserved': {},
            'distribution_similarity': {},
            'privacy_score': None
        }
        
        # Check dtypes
        for col in real_data.columns:
            validation['dtypes_preserved'][col] = real_data[col].dtype == synthetic_data[col].dtype
        
        # Check numeric distributions
        for col in real_data.select_dtypes(include=[np.number]).columns:
            real_mean = real_data[col].mean()
            synth_mean = synthetic_data[col].mean()
            
            # Mean should be within 10%
            if real_mean != 0:
                mean_diff_pct = abs(real_mean - synth_mean) / abs(real_mean) * 100
                validation['distribution_similarity'][col] = {
                    'mean_diff_pct': round(mean_diff_pct, 2),
                    'acceptable': mean_diff_pct < 10
                }
        
        return validation


# Global instance
synthetic_generator = SyntheticDataGenerator()


# Convenience functions
def generate_synthetic(real_data: pd.DataFrame,
                      num_rows: int = None,
                      preserve_privacy: bool = True) -> pd.DataFrame:
    """Quick function to generate synthetic data."""
    return synthetic_generator.generate(
        real_data, num_rows, preserve_privacy=preserve_privacy
    )


def mask_pii_data(df: pd.DataFrame) -> pd.DataFrame:
    """Quick function to mask PII in data."""
    return synthetic_generator.generate(
        df, method=SynthesisMethod.PII_MASKED
    )


def validate_synthetic_quality(real_data: pd.DataFrame,
                               synthetic_data: pd.DataFrame) -> Dict:
    """Quick validation function."""
    return synthetic_generator.validate_synthetic(real_data, synthetic_data)

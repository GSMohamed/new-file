import pytest
import pandas as pd
import numpy as np
import sys
import os

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.governance import DataGovernance

def test_quality_score_perfect():
    df = pd.DataFrame({'A': [1, 2, 3], 'B': [4, 5, 6]})
    gov = DataGovernance()
    report = gov.compute_quality_score(df)
    assert report['score'] == 100
    assert report['completeness'] == 100
    assert report['uniqueness'] == 100

def test_quality_score_missing():
    df = pd.DataFrame({'A': [1, np.nan], 'B': [4, 5]})
    gov = DataGovernance()
    report = gov.compute_quality_score(df)
    # 1 missing out of 4 cells = 25% missing -> 75% completeness
    assert report['completeness'] == 75.0

def test_quality_score_duplicates():
    df = pd.DataFrame({'A': [1, 1], 'B': [2, 2]})
    gov = DataGovernance()
    report = gov.compute_quality_score(df)
    # 1 duplicate out of 2 rows = 50% unique
    assert report['uniqueness'] == 50.0

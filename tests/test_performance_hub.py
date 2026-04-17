import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.performance_hub import build_preaggregated_extract, summarize_dataset


def test_summarize_dataset_tier_and_memory():
    df = pd.DataFrame(
        {
            "date": pd.date_range("2025-01-01", periods=1000, freq="D"),
            "region": np.random.choice(["A", "B", "C"], 1000),
            "revenue": np.random.rand(1000) * 1000,
        }
    )
    summary = summarize_dataset(df)
    assert summary["rows"] == 1000
    assert summary["columns"] == 3
    assert summary["memory_mb"] > 0
    assert summary["tier"] in {"small", "medium", "large"}


def test_build_preaggregated_extract_returns_reduced_for_large_data():
    n = 250_000
    df = pd.DataFrame(
        {
            "Order Date": pd.date_range("2024-01-01", periods=n, freq="h"),
            "Region": np.random.choice(["MENA", "EU", "NA"], n),
            "Revenue": np.random.rand(n) * 5000,
            "Profit": np.random.rand(n) * 900,
        }
    )
    extract, meta = build_preaggregated_extract(df, max_rows=100_000)
    assert len(extract) <= 100_000
    assert meta["original_rows"] == n
    assert meta["extract_rows"] == len(extract)
    assert meta["reduction_pct"] > 0


def test_build_preaggregated_extract_sampling_fallback():
    n = 220_000
    df = pd.DataFrame(
        {
            "id": np.arange(n),
            "feature_1": np.random.rand(n),
            "feature_2": np.random.rand(n),
        }
    )
    extract, meta = build_preaggregated_extract(df, max_rows=80_000)
    assert len(extract) == 80_000
    assert meta["strategy"] in {"sampling", "time_aggregation", "full"}

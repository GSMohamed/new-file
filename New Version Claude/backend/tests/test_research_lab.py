import pytest
import pandas as pd
from app.services.research_lab_service import ResearchLabService

def test_research_lab_pca():
    df = pd.DataFrame({
        "A": [1, 2, 3, 4, 5],
        "B": [5, 4, 3, 2, 1],
        "C": [1, 1, 1, 1, 1]
    })
    service = ResearchLabService()
    result = service.run_pca(df)
    assert "explained_variance" in result
    assert "components" in result

def test_research_lab_kmeans():
    df = pd.DataFrame({
        "X": [1, 1.5, 8, 8.5, 1, 8],
        "Y": [1, 1, 8, 8, 1.5, 8.5]
    })
    service = ResearchLabService()
    result = service.run_kmeans(df, n_clusters=2)
    assert "cluster_centers" in result
    assert len(result["cluster_centers"]) == 2

def test_research_lab_anomaly():
    df = pd.DataFrame({
        "V": [10, 10, 10, 10, 1000] # 1000 is an anomaly
    })
    service = ResearchLabService()
    result = service.run_anomaly_isolation(df)
    assert "anomaly_count" in result
    assert result["total_rows"] == 5

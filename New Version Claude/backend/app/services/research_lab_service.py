import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest

class ResearchLabService:
    def run_pca(self, df: pd.DataFrame, n_components: int = 2) -> dict:
        num_cols = df.select_dtypes(include=[np.number]).dropna(axis=1)
        if len(num_cols.columns) < 2:
            return {"error": "Not enough numeric columns for PCA."}
            
        pca = PCA(n_components=n_components)
        components = pca.fit_transform(num_cols)
        
        return {
            "explained_variance": pca.explained_variance_ratio_.tolist(),
            "components": components.tolist(),
            "features": num_cols.columns.tolist()
        }

    def run_kmeans(self, df: pd.DataFrame, n_clusters: int = 3) -> dict:
        num_cols = df.select_dtypes(include=[np.number]).dropna(axis=1)
        if len(num_cols.columns) < 2:
            return {"error": "Not enough numeric columns for K-Means."}
            
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        clusters = kmeans.fit_predict(num_cols)
        
        return {
            "cluster_centers": kmeans.cluster_centers_.tolist(),
            "labels": clusters.tolist(),
            "features": num_cols.columns.tolist()
        }

    def run_anomaly_isolation(self, df: pd.DataFrame) -> dict:
        num_cols = df.select_dtypes(include=[np.number]).dropna(axis=1)
        if len(num_cols.columns) < 1:
            return {"error": "No numeric columns for Anomaly detection."}
            
        iso = IsolationForest(contamination=0.05, random_state=42)
        preds = iso.fit_predict(num_cols)
        anomalies = (preds == -1).sum()
        
        return {
            "anomaly_count": int(anomalies),
            "is_anomaly": (preds == -1).tolist(),
            "total_rows": len(df)
        }

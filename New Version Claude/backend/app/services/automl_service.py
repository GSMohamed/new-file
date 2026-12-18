"""Automated ML: detect task, train candidates, pick the best (port of automl.py)."""
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, f1_score, mean_absolute_error,
                             mean_squared_error, r2_score)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


def detect_problem(df: pd.DataFrame, target: str) -> str:
    y = df[target]
    if y.dtype == "object" or y.nunique() < 10:
        return "classification"
    return "regression" if y.nunique() / len(y) > 0.1 else "classification"


def _models(problem):
    if problem == "classification":
        return {"Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
                "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
                "Decision Tree": DecisionTreeClassifier(random_state=42)}
    return {"Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
            "Linear Regression": LinearRegression(),
            "Ridge": Ridge(random_state=42),
            "Decision Tree": DecisionTreeRegressor(random_state=42)}


def run(df: pd.DataFrame, target: str, test_size: float = 0.2) -> dict:
    problem = detect_problem(df, target)
    y = df[target]
    X = df.drop(columns=[target]).copy()
    for c in X.select_dtypes(include=["object"]).columns:
        X[c] = LabelEncoder().fit_transform(X[c].astype(str))
    X = X.fillna(X.mean(numeric_only=True)).fillna(0)
    if problem == "classification":
        y = LabelEncoder().fit_transform(y.astype(str))

    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_size, random_state=42)
    scaler = StandardScaler()
    Xtr_s, Xte_s = scaler.fit_transform(Xtr), scaler.transform(Xte)

    results = []
    for name, model in _models(problem).items():
        try:
            t0 = time.time()
            model.fit(Xtr_s, ytr)
            pred = model.predict(Xte_s)
            if problem == "classification":
                metrics = {"accuracy": round(accuracy_score(yte, pred), 4),
                           "f1": round(f1_score(yte, pred, average="weighted", zero_division=0), 4)}
                score = metrics["accuracy"]
            else:
                rmse = float(np.sqrt(mean_squared_error(yte, pred)))
                metrics = {"rmse": round(rmse, 4), "mae": round(mean_absolute_error(yte, pred), 4),
                           "r2": round(r2_score(yte, pred), 4)}
                score = metrics["r2"]
            fi = None
            if hasattr(model, "feature_importances_"):
                fi = dict(sorted(zip(X.columns, [round(float(v), 3) for v in model.feature_importances_]),
                                 key=lambda x: -x[1])[:8])
            results.append({"model": name, "score": round(score, 4),
                            "metrics": metrics, "train_seconds": round(time.time() - t0, 2),
                            "feature_importance": fi})
        except Exception:
            continue

    reverse = problem != "regression" or True  # r2 & accuracy both: higher better
    results.sort(key=lambda r: r["score"], reverse=reverse)
    return {"problem_type": problem, "best_model": results[0] if results else None,
            "leaderboard": results}
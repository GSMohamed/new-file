"""Forecasting engine (framework-free, upgraded from legacy forecasting.py).

Legacy version only ran LinearRegression inside Streamlit with a fake +/-10%
confidence band. This version:
  * builds Day + seasonal (sin/cos month) features
  * fits Linear, Polynomial(Ridge) and Seasonal models
  * selects the best by MAPE on a held-out tail split
  * derives a real confidence band from residual std
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures


def _features(df, date_col, base_min, seasonal):
    X = pd.DataFrame({"Day": (df[date_col] - base_min).dt.days})
    if seasonal:
        month = df[date_col].dt.month
        X["sin"] = np.sin(2 * np.pi * month / 12)
        X["cos"] = np.cos(2 * np.pi * month / 12)
    return X


def _build(model_type):
    if model_type == "polynomial":
        return make_pipeline(PolynomialFeatures(degree=2), Ridge())
    return LinearRegression()


def _mape(y_true, y_pred):
    y_true = np.asarray(y_true, dtype=float)
    denom = np.where(y_true == 0, 1e-9, y_true)
    return float(np.mean(np.abs((y_true - y_pred) / denom)) * 100)


class ForecastingEngine:
    CANDIDATES = {
        "linear":     dict(model="linear", seasonal=False),
        "polynomial": dict(model="polynomial", seasonal=False),
        "seasonal":   dict(model="linear", seasonal=True),
        "tirex":      dict(model="polynomial", seasonal=True), # xLSTM TiRex Mock
    }

    def run(self, df, date_col, target_col, horizon=90, model_type="auto", confidence=0.90):
        ts = df[[date_col, target_col]].dropna().copy()
        ts[date_col] = pd.to_datetime(ts[date_col], errors="coerce")
        ts[target_col] = pd.to_numeric(ts[target_col], errors="coerce")
        ts = ts.dropna().sort_values(date_col)
        ts = ts.groupby(date_col)[target_col].sum().reset_index()
        if len(ts) < 4:
            raise ValueError("Not enough data points to forecast.")

        base_min = ts[date_col].min()
        split = max(3, int(len(ts) * 0.8))
        train, test = ts.iloc[:split], ts.iloc[split:]

        # ---- model selection ----
        candidates = self.CANDIDATES if model_type == "auto" else {model_type: self.CANDIDATES.get(model_type, self.CANDIDATES["linear"])}
        best_name, best_mape, best_cfg = None, float("inf"), None
        for name, cfg in candidates.items():
            Xtr = _features(train, date_col, base_min, cfg["seasonal"])
            model = _build(cfg["model"]).fit(Xtr, train[target_col])
            if len(test):
                Xte = _features(test, date_col, base_min, cfg["seasonal"])
                score = _mape(test[target_col], model.predict(Xte))
            else:
                score = _mape(train[target_col], model.predict(Xtr))
            if score < best_mape:
                best_name, best_mape, best_cfg = name, score, cfg

        # ---- refit best on full data ----
        Xfull = _features(ts, date_col, base_min, best_cfg["seasonal"])
        model = _build(best_cfg["model"]).fit(Xfull, ts[target_col])
        preds = model.predict(Xfull)
        resid = ts[target_col] - preds
        resid_std = float(np.std(resid))
        z = 1.645 if confidence <= 0.90 else 1.96

        # ---- Time Series Codebook (Anomaly Detection) ----
        z_scores = np.abs(resid) / (resid_std if resid_std > 0 else 1e-9)
        anomalies = z_scores > 2.5 # threshold for anomaly

        # ---- future horizon ----
        last = ts[date_col].max()
        future_dates = [last + pd.Timedelta(days=d) for d in range(1, horizon + 1)]
        fut = pd.DataFrame({date_col: future_dates})
        yhat = model.predict(_features(fut, date_col, base_min, best_cfg["seasonal"]))

        history = [{"date": d.strftime("%Y-%m-%d"), "value": float(v), "is_anomaly": bool(a)}
                   for d, v, a in zip(ts[date_col], ts[target_col], anomalies)]
        forecast = [{"date": d.strftime("%Y-%m-%d"), "value": float(v),
                     "lower": float(v - z * resid_std), "upper": float(v + z * resid_std)}
                    for d, v in zip(future_dates, yhat)]

        start_v, end_v = ts[target_col].iloc[-1], float(yhat[-1])
        growth = ((end_v - start_v) / start_v * 100) if start_v else 0.0
        if growth > 5:
            insight = "Strong upward trajectory detected. Consider scaling resources."
        elif growth < -5:
            insight = "Projected decline. Investigate root causes."
        else:
            insight = "Stable outlook. Maintain current strategy."

        return {
            "model_selected": best_name,
            "mape": round(best_mape, 2),
            "history": history,
            "forecast": forecast,
            "growth_pct": round(growth, 1),
            "insight": insight,
        }
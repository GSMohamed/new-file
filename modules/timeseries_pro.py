"""
Time Series Forecasting Pro
Advanced time series analysis with multiple decomposition and forecasting methods.
Supports Linear, Polynomial, Moving Average, Exp Smoothing, Holt-Winters,
ReCast-inspired Codebook Forecasting, TiRex xLSTM Foundation Model, and Ensemble.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import streamlit as st
import warnings
import sys, os
warnings.filterwarnings("ignore")

# Add libs/ to path for torch installed on D: drive
_libs_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "libs")
if os.path.isdir(_libs_path) and _libs_path not in sys.path:
    sys.path.insert(0, _libs_path)

TORCH_IMPORT_ERROR: Optional[str] = None
TIREX_IMPORT_ERROR: Optional[str] = None
try:
    import torch
    HAS_TORCH = True
except Exception as e:
    # Catch DLL/runtime loader issues (e.g., WinError 193), not only ImportError.
    torch = None
    HAS_TORCH = False
    TORCH_IMPORT_ERROR = str(e)

tirex_load_model = None
TiRexForecastModel = None
if HAS_TORCH:
    try:
        from tirex import load_model as tirex_load_model, ForecastModel as TiRexForecastModel
        HAS_TIREX = True
    except Exception as e:
        HAS_TIREX = False
        TIREX_IMPORT_ERROR = str(e)
else:
    HAS_TIREX = False

try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import PolynomialFeatures
    from sklearn.cluster import KMeans
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    from statsmodels.tsa.seasonal import seasonal_decompose
    from statsmodels.tsa.stattools import adfuller, acf, pacf
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False


@dataclass
class ForecastResult:
    """Result of a single forecast method."""
    method: str
    train_actual: pd.Series
    train_fitted: pd.Series
    forecast_values: pd.Series
    forecast_dates: pd.DatetimeIndex
    metrics: Dict[str, float]  # MAPE, RMSE, MAE
    confidence_lower: Optional[pd.Series] = None
    confidence_upper: Optional[pd.Series] = None


@dataclass
class TimeSeriesAnalysis:
    """Full time series analysis report."""
    date_column: str
    value_column: str
    n_periods: int
    frequency: str
    stationarity_test: Dict[str, float]
    decomposition: Optional[Dict] = None
    acf_values: Optional[np.ndarray] = None
    pacf_values: Optional[np.ndarray] = None
    forecasts: List[ForecastResult] = field(default_factory=list)
    best_forecast: Optional[ForecastResult] = None


class TimeSeriesProEngine:
    """Advanced time series forecasting engine."""

    def analyze(self, df: pd.DataFrame, date_col: str, value_col: str,
                forecast_periods: int = 30, methods: List[str] = None) -> TimeSeriesAnalysis:
        """Full time series analysis and forecasting."""

        # Prepare time series
        ts_df = df[[date_col, value_col]].dropna().copy()
        ts_df[date_col] = pd.to_datetime(ts_df[date_col], errors="coerce")
        ts_df = ts_df.dropna().sort_values(date_col).reset_index(drop=True)
        ts_df = ts_df.set_index(date_col)

        series = ts_df[value_col]

        # Detect frequency
        freq = self._detect_frequency(series)

        # Stationarity test
        stat_test = self._stationarity_test(series)

        # Decomposition
        decomp = self._decompose(series, freq)

        # ACF / PACF
        acf_vals, pacf_vals = self._compute_acf_pacf(series)

        analysis = TimeSeriesAnalysis(
            date_column=date_col,
            value_column=value_col,
            n_periods=len(series),
            frequency=freq,
            stationarity_test=stat_test,
            decomposition=decomp,
            acf_values=acf_vals,
            pacf_values=pacf_vals,
        )

        # Forecasting methods
        if methods is None:
            methods = ["linear", "polynomial", "moving_avg", "exp_smoothing", "codebook"]
            if HAS_STATSMODELS:
                methods.append("holt_winters")
            if HAS_TIREX and HAS_TORCH:
                methods.append("tirex")
            methods.append("ensemble")  # always last

        for method in methods:
            try:
                result = self._forecast(series, method, forecast_periods, freq)
                analysis.forecasts.append(result)
            except Exception as e:
                pass  # Skip failed methods

        # Best forecast by MAPE
        if analysis.forecasts:
            analysis.best_forecast = min(analysis.forecasts,
                                          key=lambda f: f.metrics.get("mape", float("inf")))

        return analysis

    def _detect_frequency(self, series: pd.Series) -> str:
        """Detect time series frequency."""
        if len(series) < 2:
            return "unknown"
        try:
            freq = pd.infer_freq(series.index)
            if freq:
                return freq
        except Exception:
            pass

        # Manual detection
        diffs = pd.Series(series.index).diff().dropna()
        if len(diffs) == 0:
            return "unknown"
        median_diff = diffs.median()
        days = median_diff.days if hasattr(median_diff, "days") else 1

        if days <= 1:
            return "D"
        elif days <= 7:
            return "W"
        elif days <= 31:
            return "M"
        elif days <= 92:
            return "Q"
        else:
            return "Y"

    def _stationarity_test(self, series: pd.Series) -> Dict[str, float]:
        """Augmented Dickey-Fuller stationarity test."""
        if not HAS_STATSMODELS or len(series) < 20:
            return {"statistic": 0, "p_value": 1, "is_stationary": False}

        try:
            result = adfuller(series.dropna(), autolag="AIC")
            return {
                "statistic": round(result[0], 4),
                "p_value": round(result[1], 4),
                "is_stationary": result[1] < 0.05,
                "critical_1pct": round(result[4]["1%"], 4),
                "critical_5pct": round(result[4]["5%"], 4),
                "critical_10pct": round(result[4]["10%"], 4),
            }
        except Exception:
            return {"statistic": 0, "p_value": 1, "is_stationary": False}

    def _decompose(self, series: pd.Series, freq: str) -> Optional[Dict]:
        """Seasonal decomposition."""
        if not HAS_STATSMODELS:
            return None

        period_map = {"D": 7, "W": 52, "M": 12, "Q": 4, "Y": 1}
        period = period_map.get(freq, 7)

        if len(series) < period * 2:
            return None

        try:
            decomp = seasonal_decompose(series, model="additive", period=period)
            return {
                "trend": decomp.trend,
                "seasonal": decomp.seasonal,
                "residual": decomp.resid,
                "period": period,
            }
        except Exception:
            return None

    def _compute_acf_pacf(self, series: pd.Series) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Compute ACF and PACF."""
        if not HAS_STATSMODELS or len(series) < 20:
            return None, None

        try:
            nlags = min(40, len(series) // 2 - 1)
            acf_vals = acf(series.dropna(), nlags=nlags)
            pacf_vals = pacf(series.dropna(), nlags=nlags)
            return acf_vals, pacf_vals
        except Exception:
            return None, None

    def _forecast(self, series: pd.Series, method: str,
                  periods: int, freq: str) -> ForecastResult:
        """Generate forecast using specified method."""
        n = len(series)
        train_size = int(n * 0.8)
        train = series[:train_size]
        test = series[train_size:]

        # Numeric index for regression methods
        X_train = np.arange(len(train)).reshape(-1, 1)
        X_full = np.arange(n + periods).reshape(-1, 1)

        if method == "linear":
            return self._linear_forecast(series, train, test, periods, freq)
        elif method == "polynomial":
            return self._poly_forecast(series, train, test, periods, freq)
        elif method == "moving_avg":
            return self._moving_avg_forecast(series, train, test, periods, freq)
        elif method == "exp_smoothing":
            return self._exp_smoothing_forecast(series, train, test, periods, freq)
        elif method == "holt_winters":
            return self._holt_winters_forecast(series, train, test, periods, freq)
        elif method == "codebook":
            return self._codebook_forecast(series, train, test, periods, freq)
        elif method == "tirex":
            return self._tirex_forecast(series, train, test, periods, freq)
        elif method == "ensemble":
            return self._ensemble_forecast(series, periods, freq)
        else:
            raise ValueError(f"Unknown method: {method}")

    def _linear_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """Linear regression forecast."""
        X = np.arange(len(series)).reshape(-1, 1)
        model = LinearRegression()
        model.fit(X, series.values)

        fitted = pd.Series(model.predict(X), index=series.index)
        future_X = np.arange(len(series), len(series) + periods).reshape(-1, 1)
        forecast_vals = model.predict(future_X)
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]

        metrics = self._compute_metrics(series.values, fitted.values)
        std = np.std(series.values - fitted.values)

        return ForecastResult(
            method="Linear Regression",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(forecast_vals, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(forecast_vals - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(forecast_vals + 1.96 * std, index=forecast_dates),
        )

    def _poly_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """Polynomial regression forecast."""
        X = np.arange(len(series)).reshape(-1, 1)
        poly = PolynomialFeatures(degree=2)
        X_poly = poly.fit_transform(X)

        model = LinearRegression()
        model.fit(X_poly, series.values)

        fitted = pd.Series(model.predict(X_poly), index=series.index)
        future_X = np.arange(len(series), len(series) + periods).reshape(-1, 1)
        forecast_vals = model.predict(poly.transform(future_X))
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]

        metrics = self._compute_metrics(series.values, fitted.values)
        std = np.std(series.values - fitted.values)

        return ForecastResult(
            method="Polynomial (degree=2)",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(forecast_vals, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(forecast_vals - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(forecast_vals + 1.96 * std, index=forecast_dates),
        )

    def _moving_avg_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """Moving average forecast."""
        window = min(7, len(series) // 3)
        ma = series.rolling(window=window, min_periods=1).mean()

        last_val = ma.iloc[-1]
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]
        forecast_vals = np.full(periods, last_val)

        metrics = self._compute_metrics(series.values, ma.values)
        std = np.std(series.values - ma.values)

        return ForecastResult(
            method=f"Moving Average ({window})",
            train_actual=series,
            train_fitted=ma,
            forecast_values=pd.Series(forecast_vals, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(forecast_vals - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(forecast_vals + 1.96 * std, index=forecast_dates),
        )

    def _exp_smoothing_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """Simple exponential smoothing."""
        alpha = 0.3
        fitted = [series.values[0]]
        for i in range(1, len(series)):
            fitted.append(alpha * series.values[i] + (1 - alpha) * fitted[-1])
        fitted = pd.Series(fitted, index=series.index)

        last_val = fitted.iloc[-1]
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]
        forecast_vals = np.full(periods, last_val)

        metrics = self._compute_metrics(series.values, fitted.values)
        std = np.std(series.values - fitted.values)

        return ForecastResult(
            method="Exponential Smoothing",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(forecast_vals, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(forecast_vals - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(forecast_vals + 1.96 * std, index=forecast_dates),
        )

    def _holt_winters_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """Holt-Winters exponential smoothing."""
        period_map = {"D": 7, "W": 52, "M": 12, "Q": 4}
        sp = period_map.get(freq, 7)

        if len(series) < sp * 2:
            sp = max(2, len(series) // 3)

        try:
            model = ExponentialSmoothing(series, trend="add", seasonal="add",
                                          seasonal_periods=sp)
            fit = model.fit(optimized=True)
        except Exception:
            model = ExponentialSmoothing(series, trend="add")
            fit = model.fit(optimized=True)

        fitted = fit.fittedvalues
        forecast = fit.forecast(periods)
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]

        metrics = self._compute_metrics(series.values, fitted.values)
        std = np.std(series.values - fitted.values)

        return ForecastResult(
            method="Holt-Winters",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(forecast.values, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(forecast.values - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(forecast.values + 1.96 * std, index=forecast_dates),
        )

    def _compute_metrics(self, actual, fitted) -> Dict[str, float]:
        """Compute forecasting metrics."""
        residuals = actual - fitted
        n = len(actual)

        mae = np.mean(np.abs(residuals))
        rmse = np.sqrt(np.mean(residuals ** 2))

        # MAPE (avoid division by zero)
        nonzero = actual != 0
        if nonzero.any():
            mape = np.mean(np.abs(residuals[nonzero] / actual[nonzero])) * 100
        else:
            mape = 0

        return {
            "mae": round(float(mae), 4),
            "rmse": round(float(rmse), 4),
            "mape": round(float(mape), 2),
        }

    def _codebook_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """ReCast-inspired Codebook forecasting.
        
        Captures recurring local patterns via k-means on sliding windows,
        then uses the nearest codebook entry to project future values.
        """
        values = series.values.astype(float)
        n = len(values)

        # Sliding window size: auto-detect from data
        window = min(max(7, n // 10), 30)
        n_codebooks = min(8, max(2, n // (window * 2)))

        # Extract subsequences (sliding windows)
        subsequences = []
        for i in range(n - window):
            subseq = values[i:i + window]
            # Normalize each subsequence (z-score) to capture shape, not scale
            mu, sigma = subseq.mean(), subseq.std()
            if sigma > 1e-8:
                subseq_norm = (subseq - mu) / sigma
            else:
                subseq_norm = subseq - mu
            subsequences.append(subseq_norm)

        subsequences = np.array(subsequences)

        # K-Means clustering to build codebook
        if HAS_SKLEARN and len(subsequences) >= n_codebooks:
            kmeans = KMeans(n_clusters=n_codebooks, random_state=42, n_init=5)
            kmeans.fit(subsequences)
            codebook = kmeans.cluster_centers_  # shape: (K, window)
        else:
            # Fallback: use evenly-spaced subsequences as codebook
            indices = np.linspace(0, len(subsequences) - 1, n_codebooks, dtype=int)
            codebook = subsequences[indices]

        # Match last window to nearest codebook entry
        last_window = values[-window:]
        mu_last, sigma_last = last_window.mean(), last_window.std()
        if sigma_last > 1e-8:
            last_norm = (last_window - mu_last) / sigma_last
        else:
            last_norm = last_window - mu_last

        # Find nearest codebook entry
        distances = np.array([np.sum((last_norm - cb) ** 2) for cb in codebook])
        best_idx = np.argmin(distances)
        best_pattern = codebook[best_idx]

        # Build fitted values using codebook matching
        fitted_vals = np.zeros(n)
        for i in range(n - window):
            subseq = subsequences[i]
            dists = np.array([np.sum((subseq - cb) ** 2) for cb in codebook])
            nearest = codebook[np.argmin(dists)]
            # Denormalize
            mu_i = values[i:i + window].mean()
            sigma_i = values[i:i + window].std()
            if sigma_i > 1e-8:
                reconstructed = nearest * sigma_i + mu_i
            else:
                reconstructed = nearest + mu_i
            fitted_vals[i + window - 1] = reconstructed[-1]

        # Fill initial values
        for i in range(window - 1):
            fitted_vals[i] = values[i]

        fitted = pd.Series(fitted_vals, index=series.index)

        # Forecast: tile the best pattern forward, denormalized
        forecast_raw = []
        # Use the best pattern shape, scaled to recent data
        trend_per_step = 0
        if n > window * 2:
            recent_mean = values[-window:].mean()
            earlier_mean = values[-window * 2:-window].mean()
            trend_per_step = (recent_mean - earlier_mean) / window

        for i in range(periods):
            pattern_idx = i % window
            val = best_pattern[pattern_idx] * sigma_last + mu_last + trend_per_step * (i + 1)
            forecast_raw.append(val)

        forecast_vals = np.array(forecast_raw)
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]

        metrics = self._compute_metrics(values, fitted_vals)
        std = np.std(values - fitted_vals)

        return ForecastResult(
            method=f"Codebook (ReCast, K={n_codebooks})",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(forecast_vals, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(forecast_vals - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(forecast_vals + 1.96 * std, index=forecast_dates),
        )

    def _tirex_forecast(self, series, train, test, periods, freq) -> ForecastResult:
        """TiRex xLSTM Foundation Model forecast (35M params, zero-shot).

        Uses the real pre-trained TiRex model from HuggingFace Hub.
        Architecture: sLSTM (extended LSTM) trained on diverse time series.
        """
        if not HAS_TIREX or not HAS_TORCH:
            raise ValueError("TiRex requires 'tirex' and 'torch' packages.")

        model = _load_tirex_model()
        if model is None:
            raise ValueError("Failed to load TiRex model.")

        values = series.values.astype(np.float32)
        n = len(values)

        # Prepare context tensor: (batch=1, length)
        context = torch.tensor(values).unsqueeze(0)  # (1, N)

        # Forecast
        with torch.no_grad():
            quantiles, mean = model.forecast(
                context=context,
                prediction_length=periods,
            )

        # Extract results: mean is (1, periods), quantiles is (1, periods, n_quantiles)
        forecast_vals = mean.squeeze(0).cpu().numpy()  # (periods,)
        forecast_dates = pd.date_range(series.index[-1], periods=periods + 1, freq=freq)[1:]

        # Confidence intervals from quantiles (10th and 90th percentiles)
        q = quantiles.squeeze(0).cpu().numpy()  # (periods, n_quantiles)
        if q.ndim == 2 and q.shape[1] >= 2:
            lower = q[:, 0]   # lowest quantile
            upper = q[:, -1]  # highest quantile
        else:
            std = np.std(values[-min(30, n):])
            lower = forecast_vals - 1.96 * std
            upper = forecast_vals + 1.96 * std

        # Build fitted values using rolling forecast on training data
        fitted_vals = np.full(n, np.nan)
        window = min(64, n // 2)
        if window > 10:
            for i in range(window, n):
                ctx = torch.tensor(values[max(0, i - window):i].astype(np.float32)).unsqueeze(0)
                with torch.no_grad():
                    _, m = model.forecast(context=ctx, prediction_length=1)
                fitted_vals[i] = m.item()
        # Fill initial NaN with actual values
        for i in range(n):
            if np.isnan(fitted_vals[i]):
                fitted_vals[i] = values[i]

        fitted = pd.Series(fitted_vals, index=series.index)
        metrics = self._compute_metrics(values, fitted_vals)

        return ForecastResult(
            method="TiRex (xLSTM, 35M, Zero-Shot)",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(forecast_vals, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(lower, index=forecast_dates),
            confidence_upper=pd.Series(upper, index=forecast_dates),
        )

    def _ensemble_forecast(self, series, periods, freq) -> ForecastResult:
        """Ensemble: average of all individual method forecasts."""
        n = len(series)
        train_size = int(n * 0.8)
        train = series[:train_size]
        test = series[train_size:]

        methods = ["linear", "polynomial", "moving_avg", "exp_smoothing", "codebook"]
        if HAS_STATSMODELS:
            methods.append("holt_winters")
        if HAS_TIREX and HAS_TORCH:
            methods.append("tirex")

        results = []
        for m in methods:
            try:
                r = self._forecast(series, m, periods, freq)
                results.append(r)
            except Exception:
                pass

        if not results:
            raise ValueError("No methods succeeded for ensemble.")

        # Average fitted values
        fitted_arrays = [r.train_fitted.values for r in results]
        avg_fitted = np.mean(fitted_arrays, axis=0)
        fitted = pd.Series(avg_fitted, index=series.index)

        # Average forecasts
        forecast_arrays = [r.forecast_values.values for r in results]
        avg_forecast = np.mean(forecast_arrays, axis=0)
        forecast_dates = results[0].forecast_dates

        metrics = self._compute_metrics(series.values, avg_fitted)
        std = np.std(series.values - avg_fitted)

        return ForecastResult(
            method=f"Ensemble ({len(results)} methods)",
            train_actual=series,
            train_fitted=fitted,
            forecast_values=pd.Series(avg_forecast, index=forecast_dates),
            forecast_dates=forecast_dates,
            metrics=metrics,
            confidence_lower=pd.Series(avg_forecast - 1.96 * std, index=forecast_dates),
            confidence_upper=pd.Series(avg_forecast + 1.96 * std, index=forecast_dates),
        )


@st.cache_resource
def _load_tirex_model():
    """Lazy-load TiRex model from HuggingFace (cached)."""
    try:
        model = tirex_load_model("NX-AI/TiRex", device="cpu", backend="torch")
        return model
    except Exception:
        return None


def render_timeseries_pro_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Time Series Forecasting Pro UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(59,130,246,0.12),rgba(6,182,212,0.08));
                border:1px solid rgba(59,130,246,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#3b82f6;">📈 Time Series Forecasting Pro</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Decomposition, stationarity tests, ACF/PACF, and multi-method forecasting with confidence intervals.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if not HAS_TORCH:
        st.info("PyTorch is unavailable in this environment, so TiRex forecasting is disabled.")
        if TORCH_IMPORT_ERROR:
            st.caption(f"PyTorch load error: {TORCH_IMPORT_ERROR}")
    elif not HAS_TIREX and TIREX_IMPORT_ERROR:
        st.info("TiRex package is unavailable in this environment, so TiRex forecasting is disabled.")
        st.caption(f"TiRex load error: {TIREX_IMPORT_ERROR}")

    # Date column detection
    all_cols = df.columns.tolist()
    date_candidates = [c for c in all_cols if pd.api.types.is_datetime64_any_dtype(df[c])]
    # Also check string columns that look like dates
    for c in df.select_dtypes(include=["object"]).columns:
        try:
            pd.to_datetime(df[c].dropna().head(10), errors="raise")
            date_candidates.append(c)
        except Exception:
            pass

    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    if not date_candidates:
        st.warning("No date columns detected. Please ensure your data has a date/datetime column.")
        return
    if not num_cols:
        st.warning("No numeric columns found for forecasting.")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        date_col = st.selectbox("Date Column", date_candidates, key="tsp_date")
    with col2:
        value_col = st.selectbox("Value Column", num_cols, key="tsp_value")
    with col3:
        periods = st.number_input("Forecast Periods", 7, 365, 30, key="tsp_periods")

    available_methods = ["linear", "polynomial", "moving_avg", "exp_smoothing",
                          "holt_winters", "codebook"]
    default_methods = ["linear", "polynomial", "exp_smoothing", "codebook"]

    if HAS_TIREX and HAS_TORCH:
        available_methods.append("tirex")
        default_methods.append("tirex")

    available_methods.append("ensemble")
    default_methods.append("ensemble")

    methods = st.multiselect("Methods", available_methods,
                              default=default_methods,
                              key="tsp_methods")

    if st.button("📈 Run Analysis & Forecast", key="tsp_run", use_container_width=True):
        engine = TimeSeriesProEngine()
        with st.spinner("Analyzing time series..."):
            try:
                analysis = engine.analyze(df, date_col, value_col,
                                          forecast_periods=periods, methods=methods)
                st.session_state["tsp_analysis"] = analysis
            except Exception as e:
                st.error(f"Error: {e}")
                return

    analysis = st.session_state.get("tsp_analysis")
    if analysis is None:
        st.info("Select columns and click Run.")
        return

    # Results tabs
    tabs = st.tabs(["📊 Overview", "🔍 Decomposition", "📈 Forecasts", "🏅 Comparison"])

    with tabs[0]:
        _render_ts_overview(analysis)
    with tabs[1]:
        _render_decomposition(analysis)
    with tabs[2]:
        _render_forecasts(analysis)
    with tabs[3]:
        _render_forecast_comparison(analysis)


def _render_ts_overview(analysis: TimeSeriesAnalysis):
    """Render time series overview."""
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Data Points", f"{analysis.n_periods:,}")
    c2.metric("Frequency", analysis.frequency)
    stat = analysis.stationarity_test
    c3.metric("Stationary?", "Yes ✅" if stat.get("is_stationary") else "No ❌")
    c4.metric("ADF p-value", f"{stat.get('p_value', '-')}")

    # Stationarity details
    if stat.get("p_value"):
        color = "#10b981" if stat["is_stationary"] else "#ef4444"
        st.markdown(f"""
        <div style="background:rgba(21,29,50,0.65); border:1px solid {color}44; border-radius:12px; padding:1rem; margin:0.5rem 0;">
            <strong style="color:{color};">ADF Stationarity Test</strong><br>
            <span style="color:#94a3b8;">Statistic: {stat.get('statistic', '-')} | p-value: {stat.get('p_value', '-')}</span><br>
            <span style="color:#94a3b8;">Critical Values — 1%: {stat.get('critical_1pct', '-')} | 5%: {stat.get('critical_5pct', '-')} | 10%: {stat.get('critical_10pct', '-')}</span>
        </div>
        """, unsafe_allow_html=True)

    # ACF/PACF
    if analysis.acf_values is not None:
        col1, col2 = st.columns(2)
        with col1:
            fig = go.Figure()
            fig.add_trace(go.Bar(y=analysis.acf_values, name="ACF",
                                  marker_color="#3b82f6"))
            fig.update_layout(title="Autocorrelation (ACF)", template="plotly_dark",
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              height=300, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            if analysis.pacf_values is not None:
                fig = go.Figure()
                fig.add_trace(go.Bar(y=analysis.pacf_values, name="PACF",
                                      marker_color="#8b5cf6"))
                fig.update_layout(title="Partial Autocorrelation (PACF)", template="plotly_dark",
                                  paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                  height=300, margin=dict(l=20, r=20, t=40, b=20))
                st.plotly_chart(fig, use_container_width=True)


def _render_decomposition(analysis: TimeSeriesAnalysis):
    """Render seasonal decomposition."""
    if analysis.decomposition is None:
        st.info("Decomposition requires statsmodels and sufficient data points.")
        return

    decomp = analysis.decomposition
    components = [("Trend", decomp["trend"], "#3b82f6"),
                  ("Seasonal", decomp["seasonal"], "#10b981"),
                  ("Residual", decomp["residual"], "#f59e0b")]

    for name, component, color in components:
        if component is not None:
            fig = px.line(x=component.index, y=component.values, template="plotly_dark",
                          color_discrete_sequence=[color])
            fig.update_layout(title=name, paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=250,
                              margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig, use_container_width=True)


def _render_forecasts(analysis: TimeSeriesAnalysis):
    """Render forecast results with confidence intervals."""
    if not analysis.forecasts:
        st.warning("No forecasts generated.")
        return

    for fc in analysis.forecasts:
        st.subheader(f"📈 {fc.method}")

        # Metrics
        cols = st.columns(3)
        cols[0].metric("MAPE", f"{fc.metrics['mape']:.2f}%")
        cols[1].metric("RMSE", f"{fc.metrics['rmse']:.4f}")
        cols[2].metric("MAE", f"{fc.metrics['mae']:.4f}")

        # Chart
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=fc.train_actual.index, y=fc.train_actual.values,
                                  mode="lines", name="Actual", line=dict(color="#3b82f6")))
        fig.add_trace(go.Scatter(x=fc.train_fitted.index, y=fc.train_fitted.values,
                                  mode="lines", name="Fitted", line=dict(color="#10b981", dash="dot")))
        fig.add_trace(go.Scatter(x=fc.forecast_dates, y=fc.forecast_values.values,
                                  mode="lines", name="Forecast", line=dict(color="#ec4899", width=2)))

        if fc.confidence_lower is not None:
            fig.add_trace(go.Scatter(x=fc.forecast_dates, y=fc.confidence_upper.values,
                                      mode="lines", line=dict(width=0), showlegend=False))
            fig.add_trace(go.Scatter(x=fc.forecast_dates, y=fc.confidence_lower.values,
                                      mode="lines", line=dict(width=0), fill="tonexty",
                                      fillcolor="rgba(236,72,153,0.15)", name="95% CI"))

        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", height=400,
                          margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)


def _render_forecast_comparison(analysis: TimeSeriesAnalysis):
    """Render comparison table of all methods."""
    if not analysis.forecasts:
        st.warning("No forecasts to compare.")
        return

    st.subheader("Method Comparison")

    data = []
    for fc in analysis.forecasts:
        data.append({
            "Method": fc.method,
            "MAPE (%)": fc.metrics["mape"],
            "RMSE": fc.metrics["rmse"],
            "MAE": fc.metrics["mae"],
            "Best?": "🥇" if fc == analysis.best_forecast else "",
        })

    st.dataframe(pd.DataFrame(data).sort_values("MAPE (%)"),
                 use_container_width=True, hide_index=True)

    # Bar chart
    df_comp = pd.DataFrame(data)
    fig = px.bar(df_comp, x="Method", y="MAPE (%)", template="plotly_dark",
                 color="MAPE (%)", color_continuous_scale=["#10b981", "#f59e0b", "#ef4444"])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=350, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

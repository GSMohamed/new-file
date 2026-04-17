"""
Advanced Forecasting Module
Provides ARIMA, SARIMA, and Prophet forecasting models
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Statistical forecasting
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller, acf, pacf
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from sklearn.metrics import mean_absolute_error, mean_squared_error


@dataclass
class ForecastResult:
    """Forecast result structure."""
    model_name: str
    forecast_values: pd.Series
    confidence_intervals: pd.DataFrame
    historical_fit: pd.Series
    metrics: Dict[str, float]
    model_params: Dict[str, Any]
    training_time: float
    forecast_dates: pd.DatetimeIndex


class TimeSeriesAnalyzer:
    """Analyze time series characteristics."""
    
    @staticmethod
    def test_stationarity(series: pd.Series) -> Dict[str, Any]:
        """
        Test if time series is stationary using Augmented Dickey-Fuller test.
        
        Returns:
            Dictionary with test results and interpretation
        """
        result = adfuller(series.dropna(), autolag='AIC')
        
        return {
            'is_stationary': result[1] < 0.05,
            'adf_statistic': result[0],
            'p_value': result[1],
            'critical_values': result[4],
            'interpretation': 'Stationary' if result[1] < 0.05 else 'Non-stationary'
        }
    
    @staticmethod
    def detect_seasonality(series: pd.Series, 
                          freq: Optional[str] = None) -> Dict[str, Any]:
        """
        Detect seasonality in time series.
        
        Args:
            series: Time series data
            freq: Frequency ('D' daily, 'W' weekly, 'M' monthly, 'Q' quarterly, 'Y' yearly)
            
        Returns:
            Seasonality information
        """
        if len(series) < 2 * 7:  # Need at least 2 cycles for weekly
            return {'has_seasonality': False, 'period': None}
        
        # Determine period based on frequency
        period_map = {
            'D': 7,    # Daily -> Weekly seasonality
            'W': 52,   # Weekly -> Yearly seasonality
            'M': 12,   # Monthly -> Yearly seasonality
            'Q': 4,    # Quarterly -> Yearly seasonality
            'Y': 1     # Yearly -> No seasonality
        }
        
        period = period_map.get(freq, 7)
        
        if len(series) < 2 * period:
            return {'has_seasonality': False, 'period': period}
        
        try:
            # Decompose time series
            decomposition = seasonal_decompose(series, model='additive', period=period)
            
            # Calculate seasonality strength
            seasonal_variance = np.var(decomposition.seasonal)
            residual_variance = np.var(decomposition.resid.dropna())
            
            if residual_variance > 0:
                seasonality_strength = seasonal_variance / (seasonal_variance + residual_variance)
            else:
                seasonality_strength = 0
            
            return {
                'has_seasonality': seasonality_strength > 0.3,
                'seasonality_strength': seasonality_strength,
                'period': period,
                'seasonal_component': decomposition.seasonal,
                'trend_component': decomposition.trend,
                'residual_component': decomposition.resid
            }
            
        except Exception as e:
            return {'has_seasonality': False, 'period': period, 'error': str(e)}
    
    @staticmethod
    def find_optimal_differencing(series: pd.Series, max_d: int = 2) -> int:
        """
        Find optimal differencing order (d) for stationarity.
        
        Returns:
            Optimal differencing order
        """
        for d in range(max_d + 1):
            if d == 0:
                test_series = series
            else:
                test_series = series.diff(d).dropna()
            
            if len(test_series) < 10:
                continue
            
            result = adfuller(test_series, autolag='AIC')
            if result[1] < 0.05:
                return d
        
        return max_d


class ARIMAModel:
    """ARIMA (AutoRegressive Integrated Moving Average) model."""
    
    def __init__(self, order: Optional[Tuple[int, int, int]] = None):
        """
        Initialize ARIMA model.
        
        Args:
            order: (p, d, q) order. If None, will be auto-selected.
        """
        self.order = order
        self.model = None
        self.fitted_model = None
        self.analyzer = TimeSeriesAnalyzer()
    
    def auto_select_order(self, series: pd.Series, 
                         max_p: int = 3, max_d: int = 2, max_q: int = 3) -> Tuple[int, int, int]:
        """
        Automatically select optimal ARIMA order using AIC.
        
        Returns:
            Optimal (p, d, q) tuple
        """
        import time
        start_time = time.time()
        
        # Find optimal differencing
        d = self.analyzer.find_optimal_differencing(series, max_d)
        
        best_aic = np.inf
        best_order = (0, d, 0)
        
        # Grid search for p and q
        for p in range(max_p + 1):
            for q in range(max_q + 1):
                if p == 0 and q == 0:
                    continue
                
                try:
                    model = ARIMA(series, order=(p, d, q))
                    fitted = model.fit()
                    
                    if fitted.aic < best_aic:
                        best_aic = fitted.aic
                        best_order = (p, d, q)
                        
                except Exception:
                    continue
        
        return best_order
    
    def fit(self, series: pd.Series) -> 'ARIMAModel':
        """Fit the ARIMA model."""
        import time
        start_time = time.time()
        
        # Auto-select order if not provided
        if self.order is None:
            self.order = self.auto_select_order(series)
        
        # Fit model
        self.model = ARIMA(series, order=self.order)
        self.fitted_model = self.model.fit()
        
        self.training_time = time.time() - start_time
        
        return self
    
    def forecast(self, steps: int = 30, alpha: float = 0.05) -> ForecastResult:
        """
        Generate forecast.
        
        Args:
            steps: Number of periods to forecast
            alpha: Significance level for confidence intervals
            
        Returns:
            ForecastResult object
        """
        if self.fitted_model is None:
            raise ValueError("Model must be fitted before forecasting")
        
        # Generate forecast
        forecast_result = self.fitted_model.get_forecast(steps=steps)
        
        forecast_mean = forecast_result.predicted_mean
        conf_int = forecast_result.conf_int(alpha=alpha)
        
        # Calculate metrics on training data
        fitted_values = self.fitted_model.fittedvalues
        actual_values = self.fitted_model.model.endog
        
        # Remove NaN values
        mask = ~(np.isnan(fitted_values) | np.isnan(actual_values))
        if mask.sum() > 0:
            mae = mean_absolute_error(actual_values[mask], fitted_values[mask])
            rmse = np.sqrt(mean_squared_error(actual_values[mask], fitted_values[mask]))
            mape = np.mean(np.abs((actual_values[mask] - fitted_values[mask]) / actual_values[mask])) * 100
        else:
            mae = rmse = mape = np.nan
        
        # Generate future dates
        last_date = pd.DatetimeIndex([self.fitted_model.model.endog.index[-1]])[0]
        freq = pd.infer_freq(self.fitted_model.model.endog.index)
        
        if freq:
            future_dates = pd.date_range(start=last_date, periods=steps + 1, freq=freq)[1:]
        else:
            future_dates = pd.date_range(start=last_date + timedelta(days=1), periods=steps, freq='D')
        
        forecast_mean.index = future_dates
        conf_int.index = future_dates
        
        return ForecastResult(
            model_name=f"ARIMA{self.order}",
            forecast_values=forecast_mean,
            confidence_intervals=conf_int,
            historical_fit=pd.Series(fitted_values, index=self.fitted_model.model.endog.index),
            metrics={
                'aic': self.fitted_model.aic,
                'bic': self.fitted_model.bic,
                'mae': mae,
                'rmse': rmse,
                'mape': mape
            },
            model_params={
                'order': self.order,
                'params': self.fitted_model.params.to_dict()
            },
            training_time=self.training_time,
            forecast_dates=future_dates
        )


class SARIMAXModel:
    """SARIMA (Seasonal ARIMA) with exogenous variables."""
    
    def __init__(self, order: Optional[Tuple[int, int, int]] = None,
                 seasonal_order: Optional[Tuple[int, int, int, int]] = None):
        """
        Initialize SARIMA model.
        
        Args:
            order: (p, d, q) non-seasonal order
            seasonal_order: (P, D, Q, m) seasonal order where m is period
        """
        self.order = order
        self.seasonal_order = seasonal_order
        self.model = None
        self.fitted_model = None
        self.analyzer = TimeSeriesAnalyzer()
    
    def auto_select_params(self, series: pd.Series, 
                          freq: str = 'D') -> Tuple[Tuple[int, int, int], Tuple[int, int, int, int]]:
        """Auto-select SARIMA parameters."""
        # Determine seasonal period
        period_map = {'D': 7, 'W': 52, 'M': 12, 'Q': 4}
        m = period_map.get(freq, 7)
        
        # Check for seasonality
        seasonality = self.analyzer.detect_seasonality(series, freq)
        
        if not seasonality['has_seasonality']:
            # Fall back to ARIMA
            arima_model = ARIMAModel()
            order = arima_model.auto_select_order(series)
            return order, (0, 0, 0, m)
        
        # Select ARIMA order
        arima_model = ARIMAModel()
        order = arima_model.auto_select_order(series)
        
        # Simple seasonal order (can be improved with grid search)
        seasonal_order = (1, 1, 1, m)
        
        return order, seasonal_order
    
    def fit(self, series: pd.Series, 
           exog: Optional[pd.DataFrame] = None,
           freq: str = 'D') -> 'SARIMAXModel':
        """Fit the SARIMA model."""
        import time
        start_time = time.time()
        
        # Auto-select parameters if not provided
        if self.order is None or self.seasonal_order is None:
            self.order, self.seasonal_order = self.auto_select_params(series, freq)
        
        # Fit model
        self.model = SARIMAX(
            series,
            exog=exog,
            order=self.order,
            seasonal_order=self.seasonal_order,
            enforce_stationarity=False,
            enforce_invertibility=False
        )
        
        self.fitted_model = self.model.fit(disp=False)
        
        self.training_time = time.time() - start_time
        
        return self
    
    def forecast(self, steps: int = 30, 
                exog_future: Optional[pd.DataFrame] = None,
                alpha: float = 0.05) -> ForecastResult:
        """Generate SARIMA forecast."""
        if self.fitted_model is None:
            raise ValueError("Model must be fitted before forecasting")
        
        forecast_result = self.fitted_model.get_forecast(
            steps=steps, 
            exog=exog_future,
            alpha=alpha
        )
        
        forecast_mean = forecast_result.predicted_mean
        conf_int = forecast_result.conf_int(alpha=alpha)
        
        # Calculate metrics
        fitted_values = self.fitted_model.fittedvalues
        actual_values = self.fitted_model.model.endog
        
        mask = ~(np.isnan(fitted_values) | np.isnan(actual_values))
        if mask.sum() > 0:
            mae = mean_absolute_error(actual_values[mask], fitted_values[mask])
            rmse = np.sqrt(mean_squared_error(actual_values[mask], fitted_values[mask]))
            mape = np.mean(np.abs((actual_values[mask] - fitted_values[mask]) / actual_values[mask])) * 100
        else:
            mae = rmse = mape = np.nan
        
        # Generate future dates
        last_date = pd.DatetimeIndex([self.fitted_model.model.endog.index[-1]])[0]
        freq = pd.infer_freq(self.fitted_model.model.endog.index) or 'D'
        future_dates = pd.date_range(start=last_date, periods=steps + 1, freq=freq)[1:]
        
        forecast_mean.index = future_dates
        conf_int.index = future_dates
        
        return ForecastResult(
            model_name=f"SARIMA{self.order}{self.seasonal_order}",
            forecast_values=forecast_mean,
            confidence_intervals=conf_int,
            historical_fit=pd.Series(fitted_values, index=self.fitted_model.model.endog.index),
            metrics={
                'aic': self.fitted_model.aic,
                'bic': self.fitted_model.bic,
                'mae': mae,
                'rmse': rmse,
                'mape': mape
            },
            model_params={
                'order': self.order,
                'seasonal_order': self.seasonal_order,
                'params': self.fitted_model.params.to_dict()
            },
            training_time=self.training_time,
            forecast_dates=future_dates
        )


class ProphetModel:
    """Prophet forecasting model (if available)."""
    
    def __init__(self, yearly_seasonality: bool = True,
                 weekly_seasonality: bool = True,
                 daily_seasonality: bool = False):
        self.yearly_seasonality = yearly_seasonality
        self.weekly_seasonality = weekly_seasonality
        self.daily_seasonality = daily_seasonality
        self.model = None
        self.prophet_available = self._check_prophet()
    
    def _check_prophet(self) -> bool:
        """Check if Prophet is installed."""
        try:
            from prophet import Prophet
            return True
        except ImportError:
            return False
    
    def fit(self, series: pd.Series, 
           changepoint_prior_scale: float = 0.05) -> 'ProphetModel':
        """Fit Prophet model."""
        import time
        start_time = time.time()
        
        if not self.prophet_available:
            raise ImportError("Prophet not installed. Install with: pip install prophet")
        
        from prophet import Prophet
        
        # Prepare data for Prophet (requires 'ds' and 'y' columns)
        df = pd.DataFrame({
            'ds': series.index,
            'y': series.values
        })
        
        # Create and fit model
        self.model = Prophet(
            yearly_seasonality=self.yearly_seasonality,
            weekly_seasonality=self.weekly_seasonality,
            daily_seasonality=self.daily_seasonality,
            changepoint_prior_scale=changepoint_prior_scale
        )
        
        self.model.fit(df)
        
        self.training_time = time.time() - start_time
        
        return self
    
    def forecast(self, steps: int = 30, 
                include_history: bool = False) -> ForecastResult:
        """Generate Prophet forecast."""
        if self.model is None:
            raise ValueError("Model must be fitted before forecasting")
        
        # Create future dataframe
        future = self.model.make_future_dataframe(
            periods=steps,
            include_history=include_history
        )
        
        # Generate forecast
        forecast = self.model.predict(future)
        
        # Extract forecast period
        if include_history:
            forecast_period = forecast.tail(steps)
        else:
            forecast_period = forecast
        
        forecast_mean = forecast_period['yhat']
        conf_int = pd.DataFrame({
            'lower': forecast_period['yhat_lower'],
            'upper': forecast_period['yhat_upper']
        })
        
        # Calculate metrics on training data
        history = self.model.history
        fitted_values = self.model.predict(history)['yhat']
        actual_values = history['y'].values
        
        mae = mean_absolute_error(actual_values, fitted_values)
        rmse = np.sqrt(mean_squared_error(actual_values, fitted_values))
        mape = np.mean(np.abs((actual_values - fitted_values) / actual_values)) * 100
        
        # Future dates
        future_dates = forecast_period['ds']
        forecast_mean.index = future_dates
        conf_int.index = future_dates
        
        return ForecastResult(
            model_name="Prophet",
            forecast_values=forecast_mean,
            confidence_intervals=conf_int,
            historical_fit=fitted_values,
            metrics={
                'mae': mae,
                'rmse': rmse,
                'mape': mape
            },
            model_params={
                'changepoint_prior_scale': self.model.changepoint_prior_scale,
                'seasonality_mode': self.model.seasonality_mode
            },
            training_time=self.training_time,
            forecast_dates=future_dates
        )


class ForecastingEngine:
    """Main engine for time series forecasting."""
    
    def __init__(self):
        self.models = {
            'arima': ARIMAModel,
            'sarima': SARIMAXModel,
            'prophet': ProphetModel
        }
        self.analyzer = TimeSeriesAnalyzer()
    
    def auto_forecast(self, series: pd.Series, 
                     steps: int = 30,
                     freq: str = 'D') -> Dict[str, ForecastResult]:
        """
        Automatically select and run best forecasting model.
        
        Args:
            series: Time series data
            steps: Number of periods to forecast
            freq: Data frequency
            
        Returns:
            Dictionary of model results
        """
        results = {}
        
        # Analyze series
        stationarity = self.analyzer.test_stationarity(series)
        seasonality = self.analyzer.detect_seasonality(series, freq)
        
        # Try ARIMA
        try:
            arima = ARIMAModel()
            arima.fit(series)
            results['arima'] = arima.forecast(steps)
        except Exception as e:
            results['arima'] = None
        
        # Try SARIMA if seasonality detected
        if seasonality['has_seasonality']:
            try:
                sarima = SARIMAXModel()
                sarima.fit(series, freq=freq)
                results['sarima'] = sarima.forecast(steps)
            except Exception as e:
                results['sarima'] = None
        
        # Try Prophet if available
        try:
            prophet = ProphetModel()
            prophet.fit(series)
            results['prophet'] = prophet.forecast(steps)
        except Exception as e:
            results['prophet'] = None
        
        return results
    
    def compare_models(self, results: Dict[str, ForecastResult]) -> Dict[str, Any]:
        """Compare forecasting models and recommend best."""
        valid_results = {k: v for k, v in results.items() if v is not None}
        
        if not valid_results:
            return {"error": "No valid models to compare"}
        
        # Sort by MAPE
        sorted_models = sorted(
            valid_results.items(),
            key=lambda x: x[1].metrics.get('mape', float('inf'))
        )
        
        best_model = sorted_models[0]
        
        return {
            "best_model": best_model[0],
            "best_mape": best_model[1].metrics.get('mape'),
            "all_models": [
                {
                    "name": name,
                    "mape": result.metrics.get('mape'),
                    "rmse": result.metrics.get('rmse'),
                    "training_time": result.training_time
                }
                for name, result in sorted_models
            ],
            "recommendation": f"Use {best_model[0]} for forecasting (lowest MAPE: {best_model[1].metrics.get('mape'):.2f}%)"
        }
    
    def forecast_summary(self, result: ForecastResult) -> str:
        """Generate human-readable forecast summary."""
        summary = []
        summary.append(f"# Forecast Summary: {result.model_name}")
        summary.append("")
        summary.append(f"**Forecast Period:** {len(result.forecast_values)} periods")
        summary.append(f"**Training Time:** {result.training_time:.2f} seconds")
        summary.append("")
        summary.append("## Model Performance")
        summary.append(f"- MAE: {result.metrics.get('mae', 'N/A'):.2f}")
        summary.append(f"- RMSE: {result.metrics.get('rmse', 'N/A'):.2f}")
        summary.append(f"- MAPE: {result.metrics.get('mape', 'N/A'):.2f}%")
        summary.append("")
        summary.append("## Forecast Highlights")
        
        forecast = result.forecast_values
        summary.append(f"- Final Forecast: {forecast.iloc[-1]:.2f}")
        summary.append(f"- Mean Forecast: {forecast.mean():.2f}")
        summary.append(f"- Trend: {'Increasing' if forecast.iloc[-1] > forecast.iloc[0] else 'Decreasing'}")
        
        return "\n".join(summary)


# Global instance
forecasting_engine = ForecastingEngine()

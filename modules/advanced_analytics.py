"""
Advanced Analytics Suite Module
Cohort analysis, funnel analysis, retention analysis, CLV, and RFM analysis
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
from scipy import stats


@dataclass
class CohortMetrics:
    """Cohort analysis metrics."""
    cohort_period: str
    cohort_size: int
    retention_rates: Dict[int, float]  # period -> rate
    revenue_per_cohort: float
    lifetime_value: float


@dataclass
class FunnelStep:
    """Funnel step definition."""
    step_name: str
    step_number: int
    user_count: int
    conversion_rate: float  # from previous step
    drop_off_rate: float
    avg_time_to_convert: Optional[timedelta]


@dataclass
class RetentionCurve:
    """Retention analysis results."""
    day_1: float
    day_7: float
    day_30: float
    day_90: float
    curve_data: List[Tuple[int, float]]  # (day, retention_rate)
    half_life_days: Optional[int]


@dataclass
class CustomerMetrics:
    """Customer lifetime value metrics."""
    customer_id: str
    first_purchase: datetime
    last_purchase: datetime
    total_orders: int
    total_revenue: float
    avg_order_value: float
    purchase_frequency: float
    predicted_clv: float
    segment: str


class CohortAnalyzer:
    """Perform cohort analysis."""
    
    def __init__(self):
        self.cohort_data: Dict[str, CohortMetrics] = {}
    
    def analyze(self, df: pd.DataFrame,
               customer_id_col: str,
               date_col: str,
               value_col: str,
               cohort_period: str = 'M') -> Dict[str, CohortMetrics]:
        """
        Analyze cohorts based on first purchase date.
        
        Args:
            df: Transaction data
            customer_id_col: Customer identifier column
            date_col: Transaction date column
            value_col: Transaction value column
            cohort_period: 'D' (day), 'W' (week), 'M' (month)
        
        Returns:
            Dictionary of cohort metrics by period
        """
        # Ensure datetime
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Get first purchase date for each customer
        first_purchase = df.groupby(customer_id_col)[date_col].min().reset_index()
        first_purchase.columns = [customer_id_col, 'first_purchase']
        
        # Merge back
        df = df.merge(first_purchase, on=customer_id_col)
        
        # Create cohort period
        if cohort_period == 'M':
            df['cohort'] = df['first_purchase'].dt.to_period('M')
            df['period'] = df[date_col].dt.to_period('M')
        elif cohort_period == 'W':
            df['cohort'] = df['first_purchase'].dt.to_period('W')
            df['period'] = df[date_col].dt.to_period('W')
        else:
            df['cohort'] = df['first_purchase'].dt.date
            df['period'] = df[date_col].dt.date
        
        # Calculate periods since first purchase
        df['periods_since_first'] = (df['period'] - df['cohort']).apply(
            lambda x: x.n if hasattr(x, 'n') else (x.days if isinstance(x, timedelta) else 0)
        )
        
        # Cohort sizes
        cohort_sizes = first_purchase.groupby(
            first_purchase['first_purchase'].dt.to_period(cohort_period)
        ).size()
        
        results = {}
        
        for cohort in df['cohort'].unique():
            cohort_df = df[df['cohort'] == cohort]
            cohort_size = cohort_sizes.get(cohort, len(cohort_df[customer_id_col].unique()))
            
            # Calculate retention by period
            retention_rates = {}
            for period in range(int(cohort_df['periods_since_first'].max()) + 1):
                active_customers = cohort_df[
                    cohort_df['periods_since_first'] == period
                ][customer_id_col].nunique()
                retention_rates[period] = active_customers / cohort_size if cohort_size > 0 else 0
            
            # Calculate revenue
            total_revenue = cohort_df[value_col].sum()
            revenue_per_cohort = total_revenue / cohort_size if cohort_size > 0 else 0
            
            # Calculate CLV (simplified)
            avg_retention = np.mean(list(retention_rates.values())) if retention_rates else 0
            clv = revenue_per_cohort * avg_retention * 12  # Annualized
            
            metrics = CohortMetrics(
                cohort_period=str(cohort),
                cohort_size=cohort_size,
                retention_rates=retention_rates,
                revenue_per_cohort=revenue_per_cohort,
                lifetime_value=clv
            )
            
            results[str(cohort)] = metrics
            self.cohort_data[str(cohort)] = metrics
        
        return results
    
    def get_cohort_table(self, results: Dict[str, CohortMetrics]) -> pd.DataFrame:
        """Convert cohort results to retention table."""
        table_data = []
        
        for cohort, metrics in results.items():
            row = {'cohort': cohort, 'cohort_size': metrics.cohort_size}
            row.update({
                f'period_{k}': f"{v:.1%}" 
                for k, v in metrics.retention_rates.items()
            })
            table_data.append(row)
        
        return pd.DataFrame(table_data)


class FunnelAnalyzer:
    """Analyze conversion funnels."""
    
    def __init__(self):
        self.funnel_definitions: Dict[str, List[str]] = {}
        self.funnel_results: Dict[str, List[FunnelStep]] = {}
    
    def define_funnel(self, funnel_name: str,
                     steps: List[str]):
        """Define funnel steps."""
        self.funnel_definitions[funnel_name] = steps
    
    def analyze_funnel(self, df: pd.DataFrame,
                      user_id_col: str,
                      event_col: str,
                      timestamp_col: str,
                      funnel_name: str) -> List[FunnelStep]:
        """Analyze funnel conversion."""
        steps = self.funnel_definitions.get(funnel_name)
        if not steps:
            return []
        
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        funnel_steps = []
        previous_count = None
        
        for i, step_name in enumerate(steps):
            # Count users who reached this step
            step_users = df[df[event_col] == step_name][user_id_col].nunique()
            
            # Calculate conversion from previous step
            if previous_count is not None and previous_count > 0:
                conversion_rate = step_users / previous_count
                drop_off_rate = 1 - conversion_rate
            else:
                conversion_rate = 1.0
                drop_off_rate = 0.0
            
            # Calculate average time to convert (if not first step)
            avg_time = None
            if i > 0:
                prev_step_name = steps[i-1]
                prev_events = df[df[event_col] == prev_step_name]
                current_events = df[df[event_col] == step_name]
                
                # Match users and calculate time difference
                merged = prev_events.merge(
                    current_events,
                    on=user_id_col,
                    suffixes=('_prev', '_curr')
                )
                if not merged.empty:
                    merged['time_diff'] = (
                        merged[timestamp_col + '_curr'] - 
                        merged[timestamp_col + '_prev']
                    )
                    avg_time = merged['time_diff'].median()
            
            step = FunnelStep(
                step_name=step_name,
                step_number=i + 1,
                user_count=step_users,
                conversion_rate=conversion_rate,
                drop_off_rate=drop_off_rate,
                avg_time_to_convert=avg_time
            )
            
            funnel_steps.append(step)
            previous_count = step_users
        
        self.funnel_results[funnel_name] = funnel_steps
        
        return funnel_steps
    
    def get_funnel_visualization_data(self,
                                     funnel_name: str) -> Dict[str, Any]:
        """Get data for funnel visualization."""
        steps = self.funnel_results.get(funnel_name, [])
        
        if not steps:
            return {}
        
        return {
            'steps': [s.step_name for s in steps],
            'values': [s.user_count for s in steps],
            'conversion_rates': [s.conversion_rate for s in steps],
            'drop_off_rates': [s.drop_off_rate for s in steps],
            'overall_conversion': steps[-1].conversion_rate if steps else 0
        }
    
    def identify_bottlenecks(self, funnel_name: str,
                          threshold: float = 0.5) -> List[FunnelStep]:
        """Identify funnel bottlenecks."""
        steps = self.funnel_results.get(funnel_name, [])
        
        # Find steps with high drop-off
        bottlenecks = [
            step for step in steps 
            if step.drop_off_rate > threshold and step.step_number > 1
        ]
        
        return sorted(bottlenecks, key=lambda x: x.drop_off_rate, reverse=True)


class RetentionAnalyzer:
    """Analyze user retention."""
    
    def __init__(self):
        self.retention_curves: Dict[str, RetentionCurve] = {}
    
    def calculate_retention(self, df: pd.DataFrame,
                          user_id_col: str,
                          date_col: str,
                          event_col: str = None) -> RetentionCurve:
        """
        Calculate retention curve.
        
        Args:
            df: User activity data
            user_id_col: User identifier
            date_col: Activity date
            event_col: Optional event type filter
        
        Returns:
            Retention curve metrics
        """
        df[date_col] = pd.to_datetime(df[date_col])
        
        if event_col:
            df = df[df[event_col].notna()]
        
        # Get first activity date for each user
        first_activity = df.groupby(user_id_col)[date_col].min().reset_index()
        first_activity.columns = [user_id_col, 'first_activity']
        
        total_users = len(first_activity)
        
        # Calculate retention for each day
        retention_by_day = {}
        
        for day in [1, 7, 30, 90]:
            active_users = df[
                df[date_col] <= df[user_id_col].map(
                    first_activity.set_index(user_id_col)['first_activity']
                ) + timedelta(days=day)
            ][user_id_col].nunique()
            
            retention_by_day[day] = active_users / total_users if total_users > 0 else 0
        
        # Calculate detailed curve
        curve_data = []
        max_days = min(90, (df[date_col].max() - df[date_col].min()).days)
        
        for day in range(1, max_days + 1):
            active = df[
                df[date_col] <= df[user_id_col].map(
                    first_activity.set_index(user_id_col)['first_activity']
                ) + timedelta(days=day)
            ][user_id_col].nunique()
            
            rate = active / total_users if total_users > 0 else 0
            curve_data.append((day, rate))
        
        # Calculate half-life
        half_life = None
        for day, rate in curve_data:
            if rate <= 0.5:
                half_life = day
                break
        
        curve = RetentionCurve(
            day_1=retention_by_day.get(1, 0),
            day_7=retention_by_day.get(7, 0),
            day_30=retention_by_day.get(30, 0),
            day_90=retention_by_day.get(90, 0),
            curve_data=curve_data,
            half_life_days=half_life
        )
        
        self.retention_curves['default'] = curve
        
        return curve
    
    def compare_retention(self, df: pd.DataFrame,
                         user_id_col: str,
                         date_col: str,
                         segment_col: str) -> Dict[str, RetentionCurve]:
        """Compare retention across segments."""
        curves = {}
        
        for segment in df[segment_col].unique():
            segment_df = df[df[segment_col] == segment]
            curve = self.calculate_retention(segment_df, user_id_col, date_col)
            curves[str(segment)] = curve
        
        return curves


class CLVCalculator:
    """Calculate Customer Lifetime Value."""
    
    def __init__(self):
        self.customer_metrics: Dict[str, CustomerMetrics] = {}
    
    def calculate_clv(self, df: pd.DataFrame,
                   customer_id_col: str,
                   date_col: str,
                   value_col: str,
                   prediction_period_months: int = 12) -> Dict[str, CustomerMetrics]:
        """
        Calculate CLV for all customers.
        
        Args:
            df: Transaction data
            customer_id_col: Customer identifier
            date_col: Transaction date
            value_col: Transaction value
            prediction_period_months: Months to predict
        """
        df[date_col] = pd.to_datetime(df[date_col])
        
        results = {}
        
        for customer_id in df[customer_id_col].unique():
            customer_df = df[df[customer_id_col] == customer_id]
            
            first_purchase = customer_df[date_col].min()
            last_purchase = customer_df[date_col].max()
            total_orders = len(customer_df)
            total_revenue = customer_df[value_col].sum()
            avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
            
            # Calculate purchase frequency (orders per month)
            customer_lifetime_days = (last_purchase - first_purchase).days
            customer_lifetime_months = max(customer_lifetime_days / 30, 1)
            purchase_frequency = total_orders / customer_lifetime_months
            
            # Simple CLV prediction
            # CLV = (Avg Order Value) × (Purchase Frequency) × (Customer Lifespan)
            predicted_clv = avg_order_value * purchase_frequency * prediction_period_months
            
            # Determine segment
            if total_revenue > 10000:
                segment = 'VIP'
            elif total_revenue > 1000:
                segment = 'High Value'
            elif total_revenue > 100:
                segment = 'Medium Value'
            else:
                segment = 'Low Value'
            
            metrics = CustomerMetrics(
                customer_id=str(customer_id),
                first_purchase=first_purchase,
                last_purchase=last_purchase,
                total_orders=total_orders,
                total_revenue=total_revenue,
                avg_order_value=avg_order_value,
                purchase_frequency=purchase_frequency,
                predicted_clv=predicted_clv,
                segment=segment
            )
            
            results[str(customer_id)] = metrics
            self.customer_metrics[str(customer_id)] = metrics
        
        return results
    
    def get_clv_summary(self) -> Dict[str, Any]:
        """Get CLV summary statistics."""
        if not self.customer_metrics:
            return {}
        
        clvs = [m.predicted_clv for m in self.customer_metrics.values()]
        revenues = [m.total_revenue for m in self.customer_metrics.values()]
        
        segments = defaultdict(list)
        for m in self.customer_metrics.values():
            segments[m.segment].append(m.predicted_clv)
        
        return {
            'total_customers': len(self.customer_metrics),
            'avg_clv': np.mean(clvs),
            'median_clv': np.median(clvs),
            'total_revenue': sum(revenues),
            'avg_revenue': np.mean(revenues),
            'by_segment': {
                segment: {
                    'count': len(values),
                    'avg_clv': np.mean(values),
                    'total_clv': sum(values)
                }
                for segment, values in segments.items()
            }
        }


class RFMAnalyzer:
    """RFM (Recency, Frequency, Monetary) Analysis."""
    
    def __init__(self):
        self.rfm_scores: Dict[str, Dict] = {}
    
    def calculate_rfm(self, df: pd.DataFrame,
                     customer_id_col: str,
                     date_col: str,
                     value_col: str,
                     analysis_date: datetime = None) -> pd.DataFrame:
        """
        Calculate RFM scores for customers.
        
        Args:
            df: Transaction data
            customer_id_col: Customer identifier
            date_col: Transaction date
            value_col: Transaction value
            analysis_date: Reference date for recency calculation
        
        Returns:
            DataFrame with RFM scores
        """
        df[date_col] = pd.to_datetime(df[date_col])
        
        if analysis_date is None:
            analysis_date = df[date_col].max()
        
        # Calculate RFM metrics
        rfm = df.groupby(customer_id_col).agg({
            date_col: lambda x: (analysis_date - x.max()).days,  # Recency
            customer_id_col: 'count',  # Frequency
            value_col: 'sum'  # Monetary
        }).reset_index()
        
        rfm.columns = [customer_id_col, 'recency', 'frequency', 'monetary']
        
        # Calculate scores (1-5, 5 is best)
        rfm['r_score'] = pd.qcut(rfm['recency'], 5, labels=[5, 4, 3, 2, 1])
        rfm['f_score'] = pd.qcut(rfm['frequency'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5])
        rfm['m_score'] = pd.qcut(rfm['monetary'], 5, labels=[1, 2, 3, 4, 5])
        
        # Convert to numeric
        rfm['r_score'] = rfm['r_score'].astype(int)
        rfm['f_score'] = rfm['f_score'].astype(int)
        rfm['m_score'] = rfm['m_score'].astype(int)
        
        # Combined RFM score
        rfm['rfm_score'] = rfm['r_score'].astype(str) + \
                           rfm['f_score'].astype(str) + \
                           rfm['m_score'].astype(str)
        
        # Segment customers
        rfm['segment'] = rfm.apply(self._segment_customer, axis=1)
        
        # Store
        for _, row in rfm.iterrows():
            self.rfm_scores[str(row[customer_id_col])] = row.to_dict()
        
        return rfm
    
    def _segment_customer(self, row: pd.Series) -> str:
        """Segment customer based on RFM scores."""
        r, f, m = row['r_score'], row['f_score'], row['m_score']
        
        # Champions: High R, F, M
        if r >= 4 and f >= 4 and m >= 4:
            return 'Champions'
        
        # Loyal Customers: High F, M, moderate R
        elif f >= 4 and m >= 3:
            return 'Loyal Customers'
        
        # Potential Loyalists: High R, moderate F, M
        elif r >= 4 and f >= 2 and m >= 2:
            return 'Potential Loyalists'
        
        # Recent Customers: High R, low F, M
        elif r >= 4 and f <= 2:
            return 'Recent Customers'
        
        # Promising: Moderate R, F, M
        elif r >= 3 and f >= 2 and m >= 2:
            return 'Promising'
        
        # Need Attention: Low R, high F, M
        elif r <= 2 and f >= 3 and m >= 3:
            return 'Need Attention'
        
        # About to Sleep: Low R, moderate F, M
        elif r <= 2 and f >= 2 and m >= 2:
            return 'About to Sleep'
        
        # At Risk: Very low R
        elif r <= 2 and f >= 4:
            return 'At Risk'
        
        # Hibernating: Low R, F, M
        elif r <= 2 and f <= 2 and m <= 2:
            return 'Hibernating'
        
        else:
            return 'Others'
    
    def get_segment_summary(self) -> Dict[str, Any]:
        """Get RFM segment summary."""
        if not self.rfm_scores:
            return {}
        
        segments = defaultdict(lambda: {'count': 0, 'avg_monetary': []})
        
        for customer_id, data in self.rfm_scores.items():
            segment = data.get('segment', 'Unknown')
            segments[segment]['count'] += 1
            segments[segment]['avg_monetary'].append(data.get('monetary', 0))
        
        return {
            segment: {
                'count': data['count'],
                'percentage': data['count'] / len(self.rfm_scores),
                'avg_monetary': np.mean(data['avg_monetary']),
                'total_monetary': sum(data['avg_monetary'])
            }
            for segment, data in segments.items()
        }


# Global instances
cohort_analyzer = CohortAnalyzer()
funnel_analyzer = FunnelAnalyzer()
retention_analyzer = RetentionAnalyzer()
clv_calculator = CLVCalculator()
rfm_analyzer = RFMAnalyzer()


# Convenience functions
def analyze_cohorts(df: pd.DataFrame,
                   customer_id_col: str,
                   date_col: str,
                   value_col: str) -> Dict[str, CohortMetrics]:
    """Quick cohort analysis."""
    return cohort_analyzer.analyze(df, customer_id_col, date_col, value_col)


def analyze_funnel(df: pd.DataFrame,
                  user_id_col: str,
                  event_col: str,
                  timestamp_col: str,
                  steps: List[str]) -> List[FunnelStep]:
    """Quick funnel analysis."""
    funnel_analyzer.define_funnel('default', steps)
    return funnel_analyzer.analyze_funnel(df, user_id_col, event_col, timestamp_col, 'default')


def calculate_clv(df: pd.DataFrame,
                 customer_id_col: str,
                 date_col: str,
                 value_col: str) -> Dict[str, CustomerMetrics]:
    """Quick CLV calculation."""
    return clv_calculator.calculate_clv(df, customer_id_col, date_col, value_col)


def calculate_rfm(df: pd.DataFrame,
                 customer_id_col: str,
                 date_col: str,
                 value_col: str) -> pd.DataFrame:
    """Quick RFM analysis."""
    return rfm_analyzer.calculate_rfm(df, customer_id_col, date_col, value_col)

import pandas as pd
import numpy as np
import datetime

def generate_demo_data(rows=500):
    """Generates a rich synthetic dataset for demo purposes."""
    np.random.seed(42)
    
    dates = pd.date_range(start='2024-01-01', periods=rows, freq='D')
    
    products = ['SaaS License', 'Consulting', 'Support', 'Hardware']
    regions = ['North America', 'EMEA', 'APAC', 'LATAM']
    
    data = {
        'Date': dates,
        'Product': np.random.choice(products, rows, p=[0.4, 0.3, 0.2, 0.1]),
        'Region': np.random.choice(regions, rows),
        'Sales': np.random.normal(1000, 300, rows).round(2),
        'Quantity': np.random.randint(1, 10, rows),
        'Customer Satisfaction': np.random.randint(1, 6, rows)
    }
    
    df = pd.DataFrame(data)
    
    # Add some outliers
    df.loc[10:15, 'Sales'] = df.loc[10:15, 'Sales'] * 5
    
    # Add Profit calculated with noise
    df['Profit'] = df['Sales'] * 0.3 + np.random.normal(0, 50, rows)
    
    return df

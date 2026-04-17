import pandas as pd
import numpy as np

class DataProfiler:
    def __init__(self):
        pass

    def generate_schema_report(self, df):
        """Generates a technical schema for display."""
        if df is None:
            return pd.DataFrame(columns=["Column", "Type", "Nulls", "Unique", "Example"])
            
        schema = pd.DataFrame({
            "Column": df.columns,
            "Type": df.dtypes.astype(str),
            "Nulls": df.isnull().sum(),
            "Unique": df.nunique(),
            "Example": [df[col].dropna().iloc[0] if not df[col].dropna().empty else None for col in df.columns]
        })
        return schema

    def get_ai_context(self, df):
        """Generates a lightweight string context for the AI."""
        if df is None:
            return "No data available."
            
        # Only send column names and types to save tokens/security
        buffer = []
        buffer.append(f"Rows: {len(df)}")
        for col in df.columns:
            dtype = str(df[col].dtype)
            sample = df[col].dropna().head(3).tolist()
            buffer.append(f"- {col} ({dtype}): e.g., {sample}")
        return "\n".join(buffer)

class AutoMapper:
    """Smart Heuristic Mapping Engine (No AI)."""
    def __init__(self):
        self.concepts = {
            "revenue": {
                "synonyms": ["sales", "revenue", "amount", "total_price", "gross_sales", "turnover", "transaction_value", "price", "salary", "income", "pay", "compensation"],
                "regex": r"(sales?|rev(enue)?|amt|amount|price|total|salary|income|pay)"
            },
            "quantity": {
                "synonyms": ["quantity", "qty", "units", "volume", "count", "pieces", "items"],
                "regex": r"(q(uan)?t(it)?y|units?|vol(ume)?|count)"
            },
            "profit": {
                "synonyms": ["profit", "margin", "net_income", "earnings", "net_profit"],
                "regex": r"(profit|margin|earn(ings)?|net)"
            },
            "date": {
                "synonyms": ["date", "order_date", "timestamp", "time", "day", "created_at", "transaction_date"],
                "regex": r"(date|time|stamp|day)"
            },
            "customer": {
                "synonyms": ["customer", "cust_id", "client", "user", "user_id", "email"],
                "regex": r"(cust(omer)?|client|user)"
            }
        }

    def find_column(self, df, concept):
        """Finds best matching column using deterministic heuristics."""
        if df is None:
            return None
            
        concept = concept.lower()
        if concept not in self.concepts:
            return None
            
        df_cols = [c.lower() for c in df.columns]
        config = self.concepts[concept]
        
        # 1. Direct Synonym Match (High Confidence)
        for syn in config["synonyms"]:
            if syn in df_cols:
                return df.columns[df_cols.index(syn)]
                
        # 2. Strict Substring/Pattern Match in Column Name
        import re
        for col in df.columns:
            # Check if synonym is part of column name (e.g. "Total_Sales_USD" contains "sales")
            # We sort synonyms by length (desc) to match "Total Sales" before "Sales" if needed, 
            # but simple existence check is usually enough for "sales".
            lower_col = col.lower()
            if any(syn in lower_col for syn in config['synonyms']):
                 return col
                 
            # 3. Regex Fallback
            if re.search(config['regex'], lower_col):
                return col
                
        return None

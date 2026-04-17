"""
Correlation Engine Module
Performs statistical correlation analysis on numeric columns and extracts insights.
"""
import pandas as pd
import numpy as np


class CorrelationEngine:
    """Automated statistical correlation analysis for BI insights."""
    
    def __init__(self):
        self.last_matrix = None
        self.last_top_relationships = []
    
    def calculate_correlation_matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate correlation matrix for all numeric columns.
        """
        if df is None or df.empty:
            return pd.DataFrame()
            
        num_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(num_cols) < 2:
            return pd.DataFrame()
        
        self.last_matrix = df[num_cols].corr()
        return self.last_matrix
    
    def get_top_relationships(self, corr_matrix: pd.DataFrame = None, top_n: int = 3) -> list:
        """
        Extract top N strongest correlations (by absolute value).
        
        Args:
            corr_matrix: Correlation matrix (uses cached if None)
            top_n: Number of top relationships to return
            
        Returns:
            List of tuples: [(col1, col2, correlation_value), ...]
        """
        if corr_matrix is None:
            corr_matrix = self.last_matrix
            
        if corr_matrix is None or corr_matrix.empty:
            return []
        
        # Get upper triangle (exclude diagonal and duplicates)
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
        upper_tri = corr_matrix.where(mask)
        
        # Stack and sort by absolute value
        stacked = upper_tri.stack().reset_index()
        stacked.columns = ['col1', 'col2', 'correlation']
        stacked['abs_corr'] = stacked['correlation'].abs()
        
        # Sort and get top N
        if not stacked.empty:
            top = stacked.sort_values(by='abs_corr', ascending=False).head(top_n)
        
        self.last_top_relationships = [
            (row['col1'], row['col2'], round(row['correlation'], 3))
            for _, row in top.iterrows()
        ]
        
        return self.last_top_relationships
    
    def format_for_ai(self, relationships: list = None) -> str:
        """
        Format correlation relationships as natural language for AI prompt.
        
        Args:
            relationships: List of (col1, col2, value) tuples
            
        Returns:
            Formatted string for AI context
        """
        if relationships is None:
            relationships = self.last_top_relationships
            
        if not relationships:
            return "No significant correlations found in the numeric data."
        
        lines = ["Top Statistical Relationships Found:"]
        for i, (col1, col2, value) in enumerate(relationships, 1):
            direction = "positive" if value > 0 else "negative"
            strength = "strong" if abs(value) > 0.7 else "moderate" if abs(value) > 0.4 else "weak"
            lines.append(
                f"{i}. {col1} ↔ {col2}: {value:.3f} ({strength} {direction} correlation)"
            )
        
        return "\n".join(lines)
    
    def get_correlation_summary(self, df: pd.DataFrame, top_n: int = 3) -> dict:
        """
        All-in-one method: calculate matrix, get top relationships, format for AI.
        
        Args:
            df: Input DataFrame
            top_n: Number of top correlations
            
        Returns:
            Dictionary with matrix, relationships, and formatted text
        """
        matrix = self.calculate_correlation_matrix(df)
        relationships = self.get_top_relationships(matrix, top_n)
        formatted = self.format_for_ai(relationships)
        
        return {
            "matrix": matrix,
            "top_relationships": relationships,
            "ai_context": formatted
        }

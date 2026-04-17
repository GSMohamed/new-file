import streamlit as st
import json
from modules.ai_config import AIConfig

class AIConsultant:
    def __init__(self, api_key=None):
        # API Key is now handled via AIConfig singleton usually, 
        # but for backward compatibility/direct init we allow passing it.
        self.ai = AIConfig()
        if api_key:
            self.ai.initialize(api_key)

    def generate_report(self, df_context):
        """
        Sends metadata to AI and expects a JSON response.
        df_context: String summary of the dataframe (not the full df).
        """
        prompt = f"""
        You are a Senior Business Intelligence Consultant & Data Architect.
        Analyze the following dataset schema (columns and sample values):
        
        {df_context}
        
        Your Goal: Design a comprehensive BI Dashboard strategy.
        
        CRITICAL INSTRUCTIONS:
        1. USE ONLY THE EXACT COLUMN NAMES PROVIDED ABOVE.
        2. RETURN A VALID JSON OBJECT ONLY.
        
        Structure:
        {{
            "domain": "Industry Name",
            "manager_view": {{
                "summary": "Strategic overview for decision makers.",
                "kpis": [{{ "name": "KPI", "dna": "df['col'].sum()", "lineage": "desc" }}],
                "visuals": [{{ "title": "Chart Title", "type": "bar/line", "columns": ["x", "y"] }}]
            }},
            "analyst_view": {{
                "summary": "Technical deep dive for analysts.",
                "kpis": [{{ "name": "Metric", "dna": "df['col'].std()", "lineage": "desc" }}],
                "visuals": [{{ "title": "Chart Title", "type": "scatter/hist/box", "columns": ["x", "y"] }}]
            }},
            "employee_view": {{
                "summary": "Simple text explanation for non-technical staff. Focus on 'Where is the problem?'.",
                "kpis": [{{ "name": "Simple Metric", "dna": "df['col'].mean()", "lineage": "desc" }}],
                "visuals": [{{ "title": "Chart Title", "type": "bar/pie", "columns": ["x", "y"] }}]
            }}
        }}
        """
        
        response = self.ai.chat(prompt, system_role="You are a JSON-only API. Output strict JSON.")
        
        # Cleanup potential markdown wrapping provided by some LLMs
        if isinstance(response, str):
            clean_res = response.replace("```json", "").replace("```", "").strip()
            try:
                return json.loads(clean_res)
            except json.JSONDecodeError:
                return {"error": "Failed to parse AI response", "raw": response}
        return response

    def map_concepts(self, df_columns):
        """
        Asks AI to map standard business concepts to actual column names.
        df_columns: List of strings.
        """
        prompt = f"""
        You are a Data Mapper. Map these Standard Concepts to the most appropriate column name from the User's Dataset.
        
        User Columns: {list(df_columns)}
        
        Standard Concepts to Find:
        - "Sales_Col": Best column for Revenue/Sales/Amount.
        - "Qty_Col": Best column for Quantity/Units.
        - "Profit_Col": Best column for Profit/Margin.
        - "Date_Col": Best column for Transaction Date.
        - "Customer_Col": Best column for Customer ID/Name.
        
        CRITICAL: 
        1. Return Strict JSON: {{"Sales_Col": "actual_name", "Qty_Col": "actual_name" ...}}
        2. If NO matching column exists for a concept, return null.
        3. Do not Hallucinate. Use exact strings from User Columns.
        """
        
        response = self.ai.chat(prompt, system_role="You are a JSON-only Data Mapper.")
        
        # Parse JSON
        if isinstance(response, str):
            clean_res = response.replace("```json", "").replace("```", "").strip()
            try:
                return json.loads(clean_res)
            except:
                return {}
        return {}

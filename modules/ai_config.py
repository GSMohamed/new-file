import os
import streamlit as st
from openai import OpenAI

class AIConfig:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AIConfig, cls).__new__(cls)
            cls._instance.client = None
            cls._instance.model = "gpt-4-turbo" # Or compatible
            cls._instance.provider = None  # "openai", "perplexity", "gemini"
        return cls._instance

    def initialize(self, api_key):
        """Initializes the AI Client with the given key."""
        if not api_key:
            return False
            
        # Reset client for new key
        self.client = None
        
        if api_key.startswith("pplx-"):
            # Perplexity Configuration
            self.client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
            self.model = "sonar-pro"
            self.provider = "perplexity"
        elif api_key.startswith("AIza"):
            # Gemini Configuration (via OpenAI-compatible endpoint)
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
            )
            self.model = "gemini-2.0-flash"
            self.provider = "gemini"
        else:
            # Standard OpenAI Configuration
            self.client = OpenAI(api_key=api_key)
            self.model = "gpt-4-turbo"
            self.provider = "openai"
        return True

    def get_client(self):
        return self.client

    def chat(self, prompt, system_role="You are a helpful assistant."):
        """Wrapper for chat completion with error handling."""
        if not self.client:
            return {"error": "AI Client not initialized."}
            
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_role},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2 # Low temperature for consistent JSON
            )
            return response.choices[0].message.content
        except Exception as e:
            return {"error": str(e)}

    def get_ai_intelligence(self, metadata: str, correlations: str = "") -> dict:
        """
        Singleton method that calls AI once per dataset and caches results.
        
        Args:
            metadata: Dataset schema and summary
            correlations: Formatted correlation insights
            
        Returns:
            Parsed JSON response or error dict
        """
        import json
        import time
        
        # Check cache first
        cache_key = f"ai_intelligence_{hash(metadata + correlations)}"
        if cache_key in st.session_state:
            return st.session_state[cache_key]
        
        if not self.client:
            return {"error": "AI Client not initialized. Please provide API key."}
        
        prompt = f"""
        You are a Senior Business Intelligence Consultant analyzing a dataset.
        
        DATASET SCHEMA:
        {metadata}
        
        STATISTICAL INSIGHTS:
        {correlations}
        
        Provide a comprehensive BI strategy as JSON with this EXACT structure:
        {{
            "domain": "Industry/Business sector name",
            "kpis": [
                {{"name": "KPI Name", "formula": "Calculation logic", "description": "Business meaning"}}
            ],
            "correlations_explained": [
                {{"relationship": "Column A ↔ Column B", "correlation": 0.85, "business_meaning": "One sentence explanation"}}
            ],
            "dashboard_layout": {{
                "manager_view": {{
                    "summary": "Strategic focus for executives",
                    "visuals": [
                        {{"title": "Chart Title", "type": "bar", "columns": ["x_col", "y_col"], "insight": "What this shows"}}
                    ]
                }},
                "analyst_view": {{
                    "summary": "Deep-dive analysis focus",
                    "visuals": [
                        {{"title": "Correlation Heatmap", "type": "heatmap", "columns": [], "insight": "Statistical relationships"}}
                    ]
                }},
                "employee_view": {{
                    "summary": "Action-oriented simple view",
                    "visuals": [
                        {{"title": "Simple Chart", "type": "bar", "columns": ["x_col", "y_col"], "insight": "Key takeaway"}}
                    ]
                }}
            }}
        }}
        
        CRITICAL: Only use column names from the provided schema. Return ONLY valid JSON.
        """
        
        # Retry logic with exponential backoff
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a JSON-only API. Output strictly valid JSON with no markdown."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1
                )
                
                content = response.choices[0].message.content
                
                # Clean markdown wrappers
                clean = content.replace("```json", "").replace("```", "").strip()
                
                # Parse JSON
                result = json.loads(clean)
                
                # Cache successful result
                st.session_state[cache_key] = result
                return result
                
            except json.JSONDecodeError as e:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return {"error": f"Failed to parse AI response: {e}", "raw": content}
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return {"error": str(e)}
        
        return {"error": "Max retries exceeded"}

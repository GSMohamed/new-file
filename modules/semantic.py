import pandas as pd
import numpy as np
import json
import os
import re
from fuzzywuzzy import fuzz
from fuzzywuzzy import process
import datetime
import threading
from modules.profiler import AutoMapper


class ConceptResults(list):
    """
    Backward-compatible concept container:
    - Iterable like list[dict]
    - Supports string membership by concept name (e.g., 'order_date' in concepts)
    """
    def __contains__(self, item):
        if isinstance(item, str):
            return any(isinstance(entry, dict) and entry.get("name") == item for entry in self)
        return super().__contains__(item)


class SemanticLayer:
    def __init__(self):
        self.mapper = AutoMapper()
        self.lock = threading.RLock()
        self.last_logic_explanation = ""
        self.overrides = {} # Stores AI-determined mappings
        
        # Definitions now use the mapper inside the function
        self.metric_definitions = {
            "Total Revenue": {
                "func": self._calc_revenue,
                "desc": "Calculated as Sum of (Sales * Quantity). Checks for 'Sales' and 'Quantity' columns (case-insensitive).",
                "type": "currency"
            },
            "Average Order Value": {
                "func": self._calc_aov,
                "desc": "Average value of the 'Sales' or 'Amount' column.",
                "type": "currency"
            },
            "Total Transactions": {
                "func": lambda df: len(df),
                "desc": "Count of all rows in the dataset.",
                "type": "number"
            },
            "Profit Margin": {
                "func": self._calc_margin,
                "desc": "(Total Profit / Total Sales) * 100. Requires 'Profit' and 'Sales' columns.",
                "type": "percent"
            }
        }
        self.knowledge_file = "modules/knowledge_base.json"
        self.knowledge_base = self._load_knowledge()

    def _default_synonym_map(self):
        """
        Built-in fallback synonyms to keep detection functional even if KB is reset.
        """
        return {
            "Revenue": ["revenue", "sales", "amount", "total", "income", "gmv", "turnover"],
            "Cost": ["cost", "spend", "expense", "cogs"],
            "Profit": ["profit", "margin", "earnings"],
            "Quantity": ["qty", "quantity", "units", "volume", "count", "items"],
        }

    def _load_knowledge(self):
        if os.path.exists(self.knowledge_file):
            try:
                with open(self.knowledge_file, "r", encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {"confirmed_rules": {"metrics": {}, "concepts": {}}, "user_suggestions": {}, "conflicts": {}, "file_fingerprints": {}, "synonym_map": {}, "auto_trained_files": []}
        return {"confirmed_rules": {"metrics": {}, "concepts": {}}, "user_suggestions": {}, "conflicts": {}, "file_fingerprints": {}, "synonym_map": {}, "auto_trained_files": []}

    def _save_knowledge(self):
        with self.lock:
            with open(self.knowledge_file, "w", encoding='utf-8') as f:
                json.dump(self.knowledge_base, f, indent=4, ensure_ascii=False)

    def ai_inference_classification(self, df, ai_config, fingerprint=None):
        """
        Uses the LLM to suggest classifications for all columns.
        """
        if df is None:
            return []
            
        if fingerprint and fingerprint in self.knowledge_base.get("auto_trained_files", []):
            return "Already Trained"
            
        cols = df.columns.tolist()
        
        # --- SMART FILTERING ---
        known_metrics = self.knowledge_base["confirmed_rules"]["metrics"]
        known_concepts = self.knowledge_base["confirmed_rules"]["concepts"]
        
        unknown_cols = []
        for col in cols:
            if col in known_metrics or col in known_concepts:
                continue
            unknown_cols.append(col)
            
        if not unknown_cols:
            if fingerprint:
                with self.lock:
                    if "auto_trained_files" not in self.knowledge_base:
                        self.knowledge_base["auto_trained_files"] = []
                    if fingerprint not in self.knowledge_base["auto_trained_files"]:
                        self.knowledge_base["auto_trained_files"].append(fingerprint)
                        self._save_knowledge()
            return "All Columns Already Known"

        sample = df.head(5)[unknown_cols].to_dict(orient='records')
        
        prompt = f"""
أنت الآن محرك الاستدلال لتدريب المنصة. مهمتك هي تحليل الأعمدة المجهولة واقتراح التصنيف الأمثل.
الأعمدة الحالية المطلوب تحليلها: {unknown_cols}
عينة بيانات: {sample}

القواعد الذهبية الحالية (للسياق فقط):
المقاييس: {known_metrics}
المفاهيم: {known_concepts}

المهام:
1. لكل عمود في القائمة المجهولة فقط، حدد النوع: (Identifier, Metric, Category, Currency, Time Dimension).
2. صنفه كـ "AI_Suggested".

أرسل النتيجة بتنسيق JSON حصراً:
[
  {{"Column": "Name", "Type": "Metric", "Status": "AI_Suggested", "Reason": "Optional"}},
  ...
]
"""
        try:
            response = ai_config.get_json_response(prompt)
            if isinstance(response, list):
                for item in response:
                    col = item.get("Column")
                    ctype = item.get("Type")
                    if not col or not ctype: continue
                    
                    is_metric = ctype in ["Metric", "Currency"]
                    self.learn_from_feedback(col, ctype, persona="AI_Agent", is_metric=is_metric)
                
                if fingerprint:
                    with self.lock:
                        if "auto_trained_files" not in self.knowledge_base:
                            self.knowledge_base["auto_trained_files"] = []
                        if fingerprint not in self.knowledge_base["auto_trained_files"]:
                            self.knowledge_base["auto_trained_files"].append(fingerprint)
                            self._save_knowledge()
                    
                return response
        except Exception as e:
            return []
        
        return []

    def learn_from_feedback(self, col, classification, persona="User", is_metric=True, aggregation=None):
        """
        Learns from manual adjustments. 
        - Admin: Updates confirmed_rules directly.
        - User: Updates user_suggestions (needs 5 confirmations).
        - Conflicts: If User disagrees with existing rules.
        """
        if persona == "Admin":
            # Remove from both potential targets first to handle type changes cleanly
            self.knowledge_base["confirmed_rules"]["metrics"].pop(col, None)
            self.knowledge_base["confirmed_rules"]["concepts"].pop(col, None)
            
            target = "metrics" if is_metric else "concepts"
            
            # Store as dict if agg is provided, else just the type string
            if is_metric and aggregation:
                self.knowledge_base["confirmed_rules"][target][col] = {
                    "type": classification,
                    "aggregation": aggregation
                }
            else:
                self.knowledge_base["confirmed_rules"][target][col] = classification
            # Remove from suggestions/conflicts if exists
            self.knowledge_base["user_suggestions"].pop(col, None)
            self.knowledge_base["conflicts"].pop(col, None)
        elif persona == "AI_Agent":
            # AI Agent suggestions: check for conflicts with Golden Rules first
            confirmed_m = self.knowledge_base["confirmed_rules"]["metrics"]
            confirmed_c = self.knowledge_base["confirmed_rules"]["concepts"]
            
            existing_val = confirmed_m.get(col) or confirmed_c.get(col)
            
            if existing_val and existing_val != classification:
                # Conflict between AI suggestion and Golden Rule
                self.knowledge_base["conflicts"][col] = {
                    "confirmed_val": existing_val,
                    "user_val": classification, # 'user_val' here is the AI suggestion
                    "status": "AI_Proposed_Change",
                    "timestamp": str(datetime.datetime.now())
                }
            elif col not in self.knowledge_base["user_suggestions"]:
                # MODERATION: AI suggestions are now held for review
                self.knowledge_base["user_suggestions"][col] = {
                    "type": classification,
                    "is_metric": is_metric,
                    "usage_count": 1,
                    "voters": ["AI"],
                    "status": "Pending_Review"
                }
        else:
            # Check for conflicts
            confirmed = self.knowledge_base["confirmed_rules"]["metrics" if is_metric else "concepts"]
            if col in confirmed and confirmed[col] != classification:
                self.knowledge_base["conflicts"][col] = {
                    "confirmed_val": confirmed[col],
                    "user_val": classification,
                    "status": "Frozen"
                }
                return "Conflict Detected"

            # Update suggestions
            if col not in self.knowledge_base["user_suggestions"]:
                self.knowledge_base["user_suggestions"][col] = {
                    "type": classification,
                    "is_metric": is_metric,
                    "usage_count": 1,
                    "voters": [persona],
                    "status": "Pending_Review"
                }
            else:
                sug = self.knowledge_base["user_suggestions"][col]
                if sug["type"] == classification:
                    sug["usage_count"] += 1
                    if persona not in sug.get("voters", []):
                        sug.setdefault("voters", []).append(persona)
                    # MODERATION: Never auto-promote, just increase signal count
                else:
                    # Contradicting suggestion
                    self.knowledge_base["conflicts"][col] = {
                        "suggestion_val": sug["type"],
                        "user_val": classification,
                        "status": "Contradictory Suggestions"
                    }

        self._save_knowledge()
        return "Learned"

    
    def _fuzzy_lookup(self, col_name, target_dict, threshold=85):
        """Find the best match in the knowledge base using fuzzy similarity."""
        if not target_dict:
            return None, 0
        
        # Exact match first
        if col_name in target_dict:
            return col_name, 100
            
        # Fuzzy match
        best_match, score = process.extractOne(col_name, target_dict.keys(), scorer=fuzz.token_sort_ratio)
        if score >= threshold:
            return best_match, score
        return None, score

    def detect_metrics(self, df):
        """
        Detect Potential KPIs using Fuzzy Synonym Mapping AND Strict PIL Rules.
        """
        if df is None:
            return []
        metrics = []
        all_cols = df.columns.tolist()
        
        confirmed_metrics = self.knowledge_base.get("confirmed_rules", {}).get("metrics", {})
        
        # Helper Patterns
        id_patterns = ['id', 'code', 'key', 'ref', 'no', 'num', 'uuid', 'serial', 'index', 'pk', 'fk']
        date_patterns = ['date', 'time', 'year', 'month', 'day', 'quarter', 'week']
        
        for col in all_cols:
            col_lower = col.lower()
            synonyms = self._default_synonym_map().copy()
            kb_synonyms = self.knowledge_base.get("synonym_map", {})
            if isinstance(kb_synonyms, dict):
                for concept, keywords in kb_synonyms.items():
                    if isinstance(keywords, list):
                        merged = list(dict.fromkeys([str(k).lower() for k in synonyms.get(concept, [])] + [str(k).lower() for k in keywords]))
                        synonyms[concept] = merged
            detected_concept = None
            for concept, keywords in synonyms.items():
                if any(str(k).lower() in col_lower for k in keywords):
                    detected_concept = concept
                    break
            
            # --- STRICT PIL FILTERING ---
            
            # 1. Skip strictly Identified IDs (unless explicitly confirmed)
            is_id = any(p in col_lower for p in id_patterns)
            # Refine ID check: must look like separate word or suffix/prefix
            # e.g. "valid" is not "id". "user_id" is "id".
            is_likely_id = False
            for p in id_patterns:
                if p == col_lower or f"_{p}" in col_lower or f"{p}_" in col_lower:
                    is_likely_id = True
                    break
            
            # 2. Skip Dates
            is_likely_date = any(p in col_lower for p in date_patterns) or pd.api.types.is_datetime64_any_dtype(df[col])
            
            # 3. Skip Non-Numeric (Strict)
            is_numeric = pd.api.types.is_numeric_dtype(df[col])
            
            # --- END STRICT PIL ---

            # 1. Check Knowledge Base (Overrides PIL if User Confirmed)
            matched_col, score = self._fuzzy_lookup(col, confirmed_metrics)
            
            if matched_col:
                metrics.append({
                    "name": col,
                    "type": confirmed_metrics[matched_col],
                    "formula": f"Aggregation({col})",
                    "source": "Golden Rule",
                    "status": "Existing_Training",
                    "match_score": score
                })
                continue
            
            # If PIL says NO, and no Golden Rule -> Skip
            if (is_likely_id or (is_likely_date and not detected_concept) or not is_numeric):
                continue

            # 2. Check User Suggestions (Fuzzy)
            suggestions = self.knowledge_base.get("user_suggestions", {})
            matched_sug, sug_score = self._fuzzy_lookup(col, suggestions)
            
            if matched_sug and suggestions[matched_sug]["usage_count"] >= 1:
                 metrics.append({
                    "name": col,
                    "type": suggestions[matched_sug]["type"],
                    "formula": f"Suggested({col})",
                    "source": f"Suggested (Freq: {suggestions[matched_sug]['usage_count']})",
                    "status": "Existing_Training" if suggestions[matched_sug]["usage_count"] >= 5 else "AI_Suggested"
                })
                 continue

            # 3. Heuristic Discovery with Synonyms
            if detected_concept:
                metrics.append({
                    "name": col,
                    "type": "Target Metric" if detected_concept == "Revenue" else "Metric",
                    "formula": f"Sum({col})",
                    "source": f"Synonym Match ({detected_concept})",
                    "status": "AI_Suggested"
                })
            else:
                 # Fallback: High cardinality numeric might be a metric
                 if is_numeric and df[col].nunique() > 5: # Slightly relaxed
                     metrics.append({
                        "name": col,
                         "type": "Potential Metric",
                         "formula": f"Sum({col})",
                         "source": "Heuristic (Numeric)",
                         "status": "AI_Suggested"
                     })
                    
        return metrics

    def _find_column_by_patterns(self, df, patterns):
        """Find a column matching any of the given patterns."""
        if df is None:
             return None
             
        for col in df.columns:
            col_lower = col.lower()
            for pattern in patterns:
                if pattern in col_lower:
                    return col
        return None

    def detect_calculated_metrics(self, df):
        """
        Detect and calculate derived metrics like Total Sales.
        """
        if df is None or df.empty:
            return []
            
        calculated_metrics = []
        
        # Pattern definitions for column detection
        unit_price_patterns = ['unit_price', 'unitprice', 'unit price', 'price_per', 'سعر_الوحدة', 'سعر الوحدة']
        quantity_patterns = ['qty', 'quantity', 'الكمية', 'كمية', 'units', 'count', 'عدد']
        discount_patterns = ['discount', 'خصم', 'reduction', 'تخفيض']
        tax_patterns = ['tax', 'vat', 'ضريبة', 'ضرائب']
        total_patterns = ['total', 'sales', 'revenue', 'amount', 'إجمالي', 'مبيعات', 'الإجمالي']
        
        # Find columns
        unit_price_col = self._find_column_by_patterns(df, unit_price_patterns)
        quantity_col = self._find_column_by_patterns(df, quantity_patterns)
        discount_col = self._find_column_by_patterns(df, discount_patterns)
        tax_col = self._find_column_by_patterns(df, tax_patterns)
        existing_total_col = self._find_column_by_patterns(df, total_patterns)
        
        # Only calculate if we have price × qty but NO existing total column
        if unit_price_col and quantity_col and not existing_total_col:
            try:
                # Get numeric series
                price_series = pd.to_numeric(df[unit_price_col], errors='coerce').fillna(0)
                qty_series = pd.to_numeric(df[quantity_col], errors='coerce').fillna(0)
                
                # Base calculation: Price × Quantity
                calculated_total = price_series * qty_series
                formula_parts = [f"{unit_price_col} × {quantity_col}"]
                
                # Apply Discount (subtract)
                if discount_col:
                    discount_series = pd.to_numeric(df[discount_col], errors='coerce').fillna(0)
                    calculated_total = calculated_total - discount_series
                    formula_parts.append(f"- {discount_col}")
                
                # Apply Tax (add)
                if tax_col:
                    tax_series = pd.to_numeric(df[tax_col], errors='coerce').fillna(0)
                    calculated_total = calculated_total + tax_series
                    formula_parts.append(f"+ {tax_col}")
                
                # Sum the total
                total_value = calculated_total.sum()
                formula_str = " ".join(formula_parts)
                
                calculated_metrics.append({
                    "name": "📊 Calculated Total Sales",
                    "type": "Calculated Metric",
                    "formula": f"Sum({formula_str})",
                    "source": "Auto-Calculated",
                    "value": total_value,
                    "formatted": self.format_value(total_value, is_currency=True),
                    "algorithm": f"({formula_str}).sum()",
                    "components": {
                        "unit_price": unit_price_col,
                        "quantity": quantity_col,
                        "discount": discount_col,
                        "tax": tax_col
                    }
                })
                
            except Exception as e:
                pass  # Skip if calculation fails
        
        return calculated_metrics

    def format_value(self, value, is_currency=True, is_id=False):
        """Format number to K/M/B string, or literal for IDs to preserve precision."""
        try:
            val = float(value)
        except:
            return str(value)
            
        if is_id:
            # Literal formatting for IDs/Codes (e.g. 125,432 instead of 125K)
            return f"{val:,.0f}"
            
        sign = "$" if is_currency else ""
        if val >= 1_000_000_000:
            return f"{sign}{val / 1_000_000_000:.2f}B"
        elif val >= 1_000_000:
            return f"{sign}{val / 1_000_000:.2f}M"
        elif val >= 1_000:
            return f"{sign}{val / 1_000:.2f}K"
        else:
            return f"{sign}{val:.2f}"

    def compute_metrics(self, df, detected_metrics):
        """
        Compute actual values with smart logic for Dates and Currency.
        """
        if df is None or df.empty:
            return []
            
        results = []
        for metric in detected_metrics:
            m_res = metric.copy()
            col_name = metric['name']
            name_lower = col_name.lower()
            
            try:
                # 1. Date/Time Logic (Min-Max)
                is_date = any(x in name_lower for x in ['date', 'time', 'year', 'month', 'day'])
                if is_date or pd.api.types.is_datetime64_any_dtype(df[col_name]):
                     min_val = df[col_name].min()
                     max_val = df[col_name].max()
                     m_res['value'] = f"{min_val} to {max_val}"
                     m_res['formatted'] = f"{min_val} - {max_val}"
                     m_res['algorithm'] = "Time Range"
                     results.append(m_res)
                     continue

                # 2. Aggregation Logic
                series = pd.to_numeric(df[col_name], errors='coerce').fillna(0)
                
                # Check for user-defined aggregation in knowledge base
                confirmed_metrics = self.knowledge_base.get("confirmed_rules", {}).get("metrics", {})
                user_rule = confirmed_metrics.get(col_name)
                user_agg = None
                if isinstance(user_rule, dict):
                    user_agg = user_rule.get("aggregation")

                if user_agg:
                    algo = user_agg
                    if user_agg == "Sum": val = series.sum()
                    elif user_agg == "Average": val = series.mean()
                    elif user_agg == "Count": val = len(df)
                    elif user_agg == "Distinct Count": val = df[col_name].nunique()
                    elif user_agg == "Std Dev": val = series.std()
                    else: val = series.sum() # Fallback
                else:
                    # Default is Sum
                    val = series.sum()
                    algo = "Sum"
                    
                    # ID/Identifier columns -> DISTINCT COUNT (nunique)
                    id_patterns = ['_id', 'id_', 'id', 'code', 'key', 'ref', 'no', 'num', 'number', 'identifier', 'index']
                    is_id_column = any(x in name_lower for x in id_patterns)
                    # Extra check: if column name ends with 'id' or starts with 'id'
                    is_id_column = is_id_column or name_lower.endswith('id') or name_lower.startswith('id')
                    
                    if is_id_column:
                        val = df[col_name].nunique()
                        algo = "Distinct Count"
                    # If 'price', 'rate', or 'weight' related -> Mean (Average)
                    elif any(x in name_lower for x in ['price', 'rate', 'avg', 'average', 'weight', 'kg', 'lb', 'mass', 'ton', 'gram', 'ounce']):
                        val = series.mean()
                        algo = "Mean"
                    
                m_res['value'] = val
            
                # --- GLOBAL FORMATTING LOGIC (Applies to both User Rules and Default) ---
                # 1. Detect ID context (literal numbers vs shorthands)
                id_patterns = ['_id', 'id_', ' id', 'id ', 'code', 'key', 'ref', 'no', 'num', 'number', 'identifier', 'index', 'serial', 'customer']
                is_id_context = any(x in name_lower for x in id_patterns) or "Distinct Count" in str(algo)
                
                # 2. Detect Currency context
                is_currency = any(x in name_lower for x in ['revenue', 'sales', 'cost', 'profit', 'price', 'amount', 'money', 'value', 'budget'])
                
                # IDs/Codes should NEVER be formatted as currency or shorthand
                if is_id_context: 
                    is_currency = False 

                m_res['formatted'] = self.format_value(val, is_currency=is_currency, is_id=is_id_context)
                m_res['algorithm'] = f"{algo}({col_name})"
                    
            except Exception as e:
                m_res['value'] = 0
                m_res['formatted'] = "Error"
                m_res['reasoning'] = f"Calculation failed: {str(e)}"
                
            results.append(m_res)
        
        return results

    def analyze_dataset(self, df, fingerprint=None):
        """
        Scans all columns and maps them to known concepts with status tagging.
        """
        if df is None:
            return {"detected_metrics": [], "calculated_metrics": [], "concepts": [], "row_count": 0, "fingerprint_matched": False}
            
        detected = self.detect_metrics(df)
        computed = self.compute_metrics(df, detected)
        
        # Add calculated metrics
        calculated = self.detect_calculated_metrics(df)
        
        # Process Concepts with Fuzzy Matching
        confirmed_concepts = self.knowledge_base.get("confirmed_rules", {}).get("concepts", {})
        concept_map = {}
        concept_rows = []
        
        for col in df.columns:
            # Skip if already a metric
            if any(m['name'] == col for m in computed):
                continue
                
            matched_concept, score = self._fuzzy_lookup(col, confirmed_concepts)
            if matched_concept:
                concept_item = {
                    "name": col,
                    "concept": confirmed_concepts[matched_concept],
                    "status": "Existing_Training",
                    "score": score
                }
                concept_map[col] = concept_item
                concept_rows.append(concept_item)
            else:
                # Basic PIL Categorization for non-matched columns
                l_col = col.lower()
                if pd.api.types.is_datetime64_any_dtype(df[col]) or any(x in l_col for x in ['date', 'time', 'year', 'month', 'day', 'quarter', 'week']):
                    type_est = "Time Dimension"
                elif any(x in l_col for x in ['id', 'code', 'key', 'no']):
                    type_est = "Identifier"
                elif any(x in l_col for x in ['cat', 'type', 'group', 'class']):
                    type_est = "Category"
                else:
                    type_est = "Unclassified"
                    
                concept_item = {
                    "name": col,
                    "concept": type_est,
                    "status": "AI_Suggested"
                }
                concept_map[col] = concept_item
                concept_rows.append(concept_item)

        # Capture Fingerprint if new
        if fingerprint and fingerprint not in self.knowledge_base.get("file_fingerprints", {}):
            self.knowledge_base["file_fingerprints"][fingerprint] = {
                "metrics": [m['name'] for m in computed],
                "rows": len(df),
                "timestamp": str(pd.Timestamp.now())
            }
            self._save_knowledge()

        return {
            "detected_metrics": computed,
            "calculated_metrics": calculated,
            "concepts": ConceptResults(concept_rows),
            "concept_map": concept_map,
            "concept_rows": concept_rows,
            "row_count": len(df),
            "fingerprint_matched": fingerprint in self.knowledge_base.get("file_fingerprints", {}) if fingerprint else False
        }

    def get_available_metrics(self):
        return list(self.metric_definitions.keys())

    def calculate_metric(self, df, metric_name):
        self.last_logic_explanation = "Calculation not started."
        if metric_name not in self.metric_definitions:
            return 0.0
        
        try:
            val = self.metric_definitions[metric_name]["func"](df)
            return val
        except Exception as e:
            self.last_logic_explanation = f"Error: {str(e)}"
            return 0.0

    def get_metric_info(self, metric_name):
        return self.metric_definitions.get(metric_name, {})
        
    def get_last_logic(self):
        """Returns the explanation of the last calculation (e.g. which columns were used)."""
        return self.last_logic_explanation

    # --- Robust Calculation Helpers ---

    def _get_col(self, df, concept_key):
        """Priority: 1. AI Override, 2. AutoMapper Heuristics"""
        # 1. Check Override
        if self.overrides.get(concept_key):
             return self.overrides[concept_key]
        
        # 2. Check AutoMapper (Code Logic)
        # concept_key map: 'Sales_Col' -> 'revenue'
        concept_map = {
            "Sales_Col": "revenue",
            "Qty_Col": "quantity",
            "Profit_Col": "profit"
        }
        return self.mapper.find_column(df, concept_map.get(concept_key, ""))

    def _calc_revenue(self, df):
        sales_col = self._get_col(df, "Sales_Col")
        qty_col = self._get_col(df, "Qty_Col")
        
        if sales_col and qty_col:
            self.last_logic_explanation = f"Found 'Sales' as [{sales_col}] and 'Quantity' as [{qty_col}]. Logic: ({sales_col} * {qty_col}).sum()"
            return (df[sales_col] * df[qty_col]).sum()
        elif sales_col:
            self.last_logic_explanation = f"Found 'Sales' as [{sales_col}]. No Quantity found. Logic: {sales_col}.sum()"
            return df[sales_col].sum()
            
        self.last_logic_explanation = "Could not find Sales/Revenue column using Heuristics."
        return 0.0

    def _calc_aov(self, df):
        sales_col = self._get_col(df, "Sales_Col")
        if sales_col:
            self.last_logic_explanation = f"Found 'Sales' as [{sales_col}]. Logic: {sales_col}.mean()"
            return df[sales_col].mean()
        self.last_logic_explanation = "Could not find Sales column."
        return 0.0

    def _calc_margin(self, df):
        profit_col = self._get_col(df, "Profit_Col")
        sales_col = self._get_col(df, "Sales_Col")
        
        if profit_col and sales_col:
            total_sales = df[sales_col].sum()
            if total_sales == 0: 
                self.last_logic_explanation = "Total Sales is 0."
                return 0.0
            self.last_logic_explanation = f"Found 'Profit' as [{profit_col}] and 'Sales' as [{sales_col}]. Logic: Profit/Sales"
            return (df[profit_col].sum() / total_sales) * 100
            
        self.last_logic_explanation = f"Missing columns. Profit: {profit_col}, Sales: {sales_col}."
        return 0.0
    def _reset_kb(self):
        """Clears the entire knowledge base history."""
        self.knowledge_base = {
            "confirmed_rules": {"metrics": {}, "concepts": {}},
            "user_suggestions": {},
            "conflicts": {},
            "file_fingerprints": {},
            "synonym_map": {},
            "auto_trained_files": []
        }
        self._save_knowledge()

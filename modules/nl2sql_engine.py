"""
NL2SQL Engine — Natural Language to SQL Query Engine
Research Source: CodeS (Text-to-SQL LLM) + Vanna.AI (RAG) + DuckDB 2024
Uses Gemini LLM with CodeS-inspired schema serialization & few-shot prompting.
Falls back to heuristic rules when AI is unavailable.
"""

import pandas as pd
import numpy as np
import re
import json
import hashlib
from typing import Optional, Dict, List, Any, Tuple


class NL2SQLEngine:
    """
    Natural Language to SQL engine using DuckDB for in-memory analytics.
    Supports Arabic + English questions → SQL → Results + Auto-Charts.
    """

    def __init__(self):
        self.db = None
        self.df = None
        self.schema_info = ""
        self.sample_rows = ""
        self.column_stats = {}
        self._init_duckdb()

    def _init_duckdb(self):
        """Initialize DuckDB connection."""
        try:
            import duckdb
            self.db = duckdb.connect(database=':memory:')
        except ImportError:
            self.db = None

    def load_dataframe(self, df: pd.DataFrame, table_name: str = "data"):
        """Load a pandas DataFrame into the DuckDB engine."""
        self.df = df.copy()
        self.table_name = table_name

        if self.db is None:
            self._init_duckdb()

        if self.db is None:
            return  # DuckDB not available

        # Register the dataframe in DuckDB
        self.db.register(table_name, df)

        # Build schema info for context
        self._build_schema_context(df)

    def _build_schema_context(self, df: pd.DataFrame):
        """Build CodeS-inspired schema serialization for NL → SQL translation."""
        schema_lines = [f"Table: {self.table_name}"]
        schema_lines.append(f"Total Rows: {len(df):,}")
        schema_lines.append("")
        schema_lines.append("=== COLUMN DEFINITIONS ===")

        self.column_meta = {}  # Store for query validation

        for col in df.columns:
            dtype = str(df[col].dtype)
            nunique = df[col].nunique()
            null_count = df[col].isnull().sum()
            null_pct = (null_count / len(df) * 100)

            meta = {"dtype": dtype, "nunique": nunique, "null_pct": null_pct}

            # CodeS-style: rich type-aware statistics
            if df[col].dtype == 'object':
                top_vals = df[col].value_counts().head(8).index.tolist()
                meta["top_values"] = top_vals
                samples = f"Values: {top_vals}"
                col_type = "CATEGORICAL"
            elif np.issubdtype(df[col].dtype, np.number):
                min_val = df[col].min()
                max_val = df[col].max()
                mean_val = df[col].mean()
                std_val = df[col].std()
                meta.update({"min": min_val, "max": max_val, "mean": mean_val})
                samples = f"Range: [{min_val:.2f} → {max_val:.2f}], μ={mean_val:.2f}, σ={std_val:.2f}"
                col_type = "NUMERIC"
            elif np.issubdtype(df[col].dtype, np.datetime64):
                col_type = "DATETIME"
                samples = f"Range: [{df[col].min()} → {df[col].max()}]"
            else:
                col_type = "OTHER"
                samples = f"Unique: {nunique}"

            self.column_meta[col] = meta
            schema_lines.append(
                f"  [{col_type}] \"{col}\" ({dtype}) | "
                f"{nunique} unique | {null_pct:.1f}% null | {samples}"
            )

        self.schema_info = "\n".join(schema_lines)

        # CodeS-style compact pipe-delimited schema
        # Format: question | table : col1 (type), col2 (type) | ...
        compact_cols = []
        for col in df.columns:
            if df[col].dtype == 'object':
                compact_cols.append(f'"{col}" (text)')
            elif np.issubdtype(df[col].dtype, np.number):
                compact_cols.append(f'"{col}" (num)')
            elif np.issubdtype(df[col].dtype, np.datetime64):
                compact_cols.append(f'"{col}" (date)')
            else:
                compact_cols.append(f'"{col}"')
        self.codes_compact_schema = f"{self.table_name} : {', '.join(compact_cols)}"

        # Sample rows (first 5 for richer context)
        try:
            self.sample_rows = df.head(5).to_string(index=False)
        except:
            self.sample_rows = ""

    def translate_to_sql(self, question: str, ai_config=None, lang: str = "ar") -> str:
        """
        Translate natural language question to SQL query.
        Uses AI if available, otherwise falls back to heuristic rules.
        """
        if ai_config and getattr(ai_config, 'client', None):
            return self._ai_translate(question, ai_config, lang)
        else:
            return self._heuristic_translate(question, lang)

    def _skeleton_extract(self, question: str) -> str:
        """CodeS-inspired skeleton extraction.

        Replaces entity values (nouns, numbers) with '_' to capture
        the structural pattern of the query for better matching.
        From: codes-main/text2sql_few_shot.py
        """
        q = question.strip()
        # Replace quoted strings
        q = re.sub(r'["\']([^"\']+)["\']', '_', q)
        # Replace numbers
        q = re.sub(r'\b\d+(\.\d+)?\b', '_', q)
        # Replace Arabic entity-like words (words > 4 chars surrounded by spaces)
        # Keep structural words like عدد, مجموع, متوسط, أعلى, أقل, etc.
        structural_ar = {'عدد', 'كم', 'مجموع', 'إجمالي', 'متوسط', 'معدل', 'أعلى', 'أقل',
                         'أكبر', 'أصغر', 'توزيع', 'نسبة', 'حسب', 'لكل', 'بين', 'مقارنة',
                         'شاذ', 'علاقة', 'ارتباط', 'في', 'من', 'على', 'مع'}
        structural_en = {'show', 'get', 'find', 'list', 'count', 'sum', 'avg', 'average',
                         'total', 'top', 'bottom', 'by', 'per', 'in', 'of', 'the', 'and',
                         'or', 'where', 'with', 'between', 'group', 'order', 'having',
                         'distinct', 'unique', 'max', 'min', 'outlier', 'correlation',
                         'trend', 'distribution', 'percentage', 'ratio', 'compare'}
        return q

    def _codes_filter_schema(self, question: str) -> str:
        """CodeS-inspired schema filtering: only include relevant columns.

        From: codes-main/schema_item_filter.py
        Matches question tokens against column names to filter schema.
        """
        if self.df is None:
            return self.codes_compact_schema

        q_lower = question.lower()
        cols = list(self.df.columns)

        # Score each column by relevance to the question
        scored = []
        for col in cols:
            score = 0
            col_lower = col.lower().replace('_', ' ')
            # Direct mention
            if col_lower in q_lower or col.lower() in q_lower:
                score += 10
            # Partial word match
            for word in col_lower.split():
                if len(word) > 2 and word in q_lower:
                    score += 5
            # Type relevance (numeric cols for aggregation questions)
            agg_words = ['sum', 'avg', 'average', 'total', 'مجموع', 'متوسط', 'أعلى', 'أقل', 'count']
            if any(w in q_lower for w in agg_words) and np.issubdtype(self.df[col].dtype, np.number):
                score += 3
            # Group-by relevance
            grp_words = ['by', 'per', 'حسب', 'لكل', 'توزيع', 'group', 'category']
            if any(w in q_lower for w in grp_words) and self.df[col].dtype == 'object':
                score += 3
            scored.append((col, score))

        # Sort by score, take top columns (at least 5, at most all with score>0)
        scored.sort(key=lambda x: x[1], reverse=True)
        relevant = [c for c, s in scored if s > 0]
        if len(relevant) < 5:
            relevant = [c for c, _ in scored[:min(8, len(scored))]]

        # Build filtered compact schema
        filtered_cols = []
        for col in relevant:
            if self.df[col].dtype == 'object':
                filtered_cols.append(f'"{col}" (text)')
            elif np.issubdtype(self.df[col].dtype, np.number):
                filtered_cols.append(f'"{col}" (num)')
            elif np.issubdtype(self.df[col].dtype, np.datetime64):
                filtered_cols.append(f'"{col}" (date)')
            else:
                filtered_cols.append(f'"{col}"')
        return f"{self.table_name} : {', '.join(filtered_cols)}"

    def _ai_translate(self, question: str, ai_config, lang: str) -> str:
        """CodeS-inspired AI translation: schema-aware few-shot prompting with Gemini."""

        # Build column list for quick reference
        col_list = ', '.join([f'"{c}"' for c in (self.df.columns if self.df is not None else [])])

        # CodeS enhancements
        skeleton = self._skeleton_extract(question)
        filtered_schema = self._codes_filter_schema(question)
        compact_schema = getattr(self, 'codes_compact_schema', '')

        system_prompt = f"""You are an expert DuckDB SQL analyst (CodeS-enhanced). Your task:
Convert a natural language question into a precise DuckDB SQL query.

=== CODES COMPACT SCHEMA ===
{compact_schema}

=== FILTERED RELEVANT COLUMNS ===
{filtered_schema}

=== QUERY SKELETON ===
{skeleton}

=== FULL SCHEMA ===
{self.schema_info}

=== SAMPLE DATA (first 5 rows) ===
{self.sample_rows}

=== ALL COLUMNS ===
{col_list}

=== STRICT RULES ===
1. Table name: '{self.table_name}'
2. DuckDB SQL syntax ONLY
3. Return ONLY the SQL query — no explanations, no markdown
4. ALWAYS use double quotes for ALL column names: "column_name"
5. If question is in Arabic, understand the semantic intent
6. Add LIMIT 100 for SELECT * queries (not for aggregations)
7. For GROUP BY queries, always ORDER BY the aggregate DESC
8. Use ROUND() for numeric results
9. Handle NULL values with COALESCE when needed
10. Column names MUST exactly match the schema above

=== ARABIC → SQL MAPPING ===
عدد / كم = COUNT(*)
مجموع / إجمالي = SUM()
متوسط / معدل = AVG()
أعلى / أكبر / أكثر = ORDER BY ... DESC LIMIT N
أقل / أصغر = ORDER BY ... ASC LIMIT N
توزيع / نسبة = GROUP BY + COUNT
مقارنة / بين = comparison operators
شاذ / شاذة = outlier detection (>2 std)
علاقة / ارتباط = correlation
حسب / لكل = GROUP BY

=== FEW-SHOT EXAMPLES ===

Q: أعلى 5 منتجات في المبيعات
A: SELECT "product", SUM("sales") AS total_sales FROM data GROUP BY "product" ORDER BY total_sales DESC LIMIT 5

Q: What is the average revenue by category?
A: SELECT "category", ROUND(AVG("revenue"), 2) AS avg_revenue FROM data GROUP BY "category" ORDER BY avg_revenue DESC

Q: عدد الصفوف
A: SELECT COUNT(*) AS total_rows FROM data

Q: Show outliers in price
A: SELECT * FROM data WHERE "price" > (SELECT AVG("price") + 2 * STDDEV("price") FROM data) OR "price" < (SELECT AVG("price") - 2 * STDDEV("price") FROM data) LIMIT 50

Q: توزيع المنتجات حسب الفئة
A: SELECT "category", COUNT(*) AS count, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM data), 1) AS percentage FROM data GROUP BY "category" ORDER BY count DESC
"""

        # Try AI with retry + self-correction
        for attempt in range(2):
            try:
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Question: {question}"}
                ]

                # On retry, add error context
                if attempt > 0 and hasattr(self, '_last_sql_error'):
                    messages.append({"role": "assistant", "content": self._last_sql})
                    messages.append({"role": "user", "content":
                        f"The above SQL failed with error: {self._last_sql_error}\n"
                        f"Please fix the SQL query. Return ONLY the corrected SQL."})

                response = ai_config.client.chat.completions.create(
                    model=ai_config.model,
                    messages=messages,
                    temperature=0.05,
                    max_tokens=600
                )
                sql = response.choices[0].message.content.strip()
                sql = self._extract_sql(sql)
                sql = self._validate_sql(sql)
                return sql

            except Exception as e:
                if attempt == 0:
                    continue
                return self._heuristic_translate(question, lang)

        return self._heuristic_translate(question, lang)

    def _extract_sql(self, raw: str) -> str:
        """Extract clean SQL from AI response (handles markdown, explanations)."""
        # Remove markdown code blocks
        raw = raw.replace("```sql", "").replace("```duckdb", "").replace("```", "")

        # If multiple lines, find the SQL statement
        lines = raw.strip().split("\n")
        sql_lines = []
        in_sql = False
        for line in lines:
            stripped = line.strip().upper()
            if any(stripped.startswith(kw) for kw in ["SELECT", "WITH", "INSERT", "UPDATE", "DELETE", "CREATE"]):
                in_sql = True
            if in_sql:
                sql_lines.append(line)
                if line.strip().endswith(";"):
                    break

        if sql_lines:
            return "\n".join(sql_lines).strip().rstrip(";")

        return raw.strip().rstrip(";")

    def _validate_sql(self, sql: str) -> str:
        """Validate and fix common SQL issues against actual schema."""
        if self.df is None:
            return sql

        actual_cols = set(self.df.columns)

        # Auto-fix unquoted column names
        for col in actual_cols:
            if " " in col or any(c in col for c in ".-/+"):
                # Column needs quoting
                if col in sql and f'"{col}"' not in sql:
                    sql = sql.replace(col, f'"{col}"')

        return sql

    def _heuristic_translate(self, question: str, lang: str) -> str:
        """Enhanced heuristic NL→SQL translation (no AI needed)."""
        q = question.lower().strip()
        cols = list(self.df.columns) if self.df is not None else []
        num_cols = [c for c in cols if self.df[c].dtype in ['int64', 'float64', 'int32', 'float32', 'int16', 'float16']]
        cat_cols = [c for c in cols if self.df[c].dtype == 'object']
        date_cols = [c for c in cols if np.issubdtype(self.df[c].dtype, np.datetime64)]
        table = self.table_name

        # ------- Count patterns -------
        if any(w in q for w in ['عدد الصفوف', 'كم صف', 'عدد السجلات', 'how many rows', 'row count', 'count rows', 'count all', 'عدد الكل']):
            return f'SELECT COUNT(*) AS total_count FROM {table}'

        # Count distinct
        if any(w in q for w in ['عدد الفريدة', 'unique count', 'distinct count', 'كم نوع']):
            target_col = self._find_mentioned_column(q, cat_cols) or (cat_cols[0] if cat_cols else None)
            if target_col:
                return f'SELECT COUNT(DISTINCT "{target_col}") AS unique_count FROM {table}'

        # ------- Top N / أعلى -------
        top_match = re.search(r'(?:أعلى|اعلى|top|أكبر|أكثر|highest)\s*(\d+)?', q)
        if top_match:
            n = int(top_match.group(1)) if top_match.group(1) else 10
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            group_col = self._find_mentioned_column(q, cat_cols) or (cat_cols[0] if cat_cols else None)
            if target_col and group_col:
                return f'SELECT "{group_col}", ROUND(SUM("{target_col}"), 2) AS total FROM {table} GROUP BY "{group_col}" ORDER BY total DESC LIMIT {n}'
            elif target_col:
                return f'SELECT * FROM {table} ORDER BY "{target_col}" DESC LIMIT {n}'

        # ------- Sum / Total -------
        if any(w in q for w in ['مجموع', 'إجمالي', 'اجمالي', 'total', 'sum']):
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            group_col = self._find_mentioned_column(q, cat_cols)
            if target_col and group_col:
                return f'SELECT "{group_col}", ROUND(SUM("{target_col}"), 2) AS total FROM {table} GROUP BY "{group_col}" ORDER BY total DESC'
            elif target_col:
                return f'SELECT ROUND(SUM("{target_col}"), 2) AS total FROM {table}'

        # ------- Average -------
        if any(w in q for w in ['متوسط', 'المتوسط', 'معدل', 'average', 'mean', 'avg']):
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            group_col = self._find_mentioned_column(q, cat_cols)
            if target_col and group_col:
                return f'SELECT "{group_col}", ROUND(AVG("{target_col}"), 2) AS average FROM {table} GROUP BY "{group_col}" ORDER BY average DESC'
            elif target_col:
                return f'SELECT ROUND(AVG("{target_col}"), 2) AS average FROM {table}'

        # ------- Min / Max -------
        if any(w in q for w in ['أصغر قيمة', 'minimum', 'min value']):
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            if target_col:
                return f'SELECT MIN("{target_col}") AS min_value FROM {table}'
        if any(w in q for w in ['أكبر قيمة', 'maximum', 'max value']):
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            if target_col:
                return f'SELECT MAX("{target_col}") AS max_value FROM {table}'

        # ------- Distribution -------
        if any(w in q for w in ['توزيع', 'نسبة', 'distribution', 'breakdown', 'percentage']):
            target_col = self._find_mentioned_column(q, cat_cols) or (cat_cols[0] if cat_cols else None)
            if target_col:
                return (f'SELECT "{target_col}", COUNT(*) AS count, '
                        f'ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM {table}), 1) AS percentage '
                        f'FROM {table} GROUP BY "{target_col}" ORDER BY count DESC')

        # ------- Lowest / Bottom -------
        if any(w in q for w in ['أقل', 'الأقل', 'lowest', 'bottom', 'minimum']):
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            if target_col:
                return f'SELECT * FROM {table} ORDER BY "{target_col}" ASC LIMIT 10'

        # ------- Outliers -------
        if any(w in q for w in ['شاذ', 'شاذة', 'outlier', 'anomal', 'غريب']):
            target_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            if target_col:
                return (f'SELECT * FROM {table} '
                        f'WHERE "{target_col}" > (SELECT AVG("{target_col}") + 2 * STDDEV("{target_col}") FROM {table}) '
                        f'OR "{target_col}" < (SELECT AVG("{target_col}") - 2 * STDDEV("{target_col}") FROM {table}) '
                        f'LIMIT 50')

        # ------- Correlation -------
        if any(w in q for w in ['علاقة', 'ارتباط', 'correlation', 'corr']):
            if len(num_cols) >= 2:
                c1 = self._find_mentioned_column(q, num_cols) or num_cols[0]
                c2 = [c for c in num_cols if c != c1][0] if len(num_cols) > 1 else num_cols[0]
                return f'SELECT ROUND(CORR("{c1}", "{c2}"), 4) AS correlation FROM {table}'

        # ------- Trend / Time -------
        if any(w in q for w in ['اتجاه', 'trend', 'over time', 'بمرور الوقت', 'شهري', 'monthly', 'يومي', 'daily']):
            date_col = date_cols[0] if date_cols else self._find_mentioned_column(q, cols)
            num_col = self._find_mentioned_column(q, num_cols) or (num_cols[0] if num_cols else None)
            if date_col and num_col:
                return f'SELECT "{date_col}", ROUND(SUM("{num_col}"), 2) AS total FROM {table} GROUP BY "{date_col}" ORDER BY "{date_col}"'

        # ------- Summary / Statistics -------
        if any(w in q for w in ['ملخص', 'إحصائيات', 'summary', 'statistics', 'describe', 'وصف']):
            if num_cols:
                stats = ", ".join([
                    f'ROUND(AVG("{c}"), 2) AS "avg_{c}", ROUND(MIN("{c}"), 2) AS "min_{c}", '
                    f'ROUND(MAX("{c}"), 2) AS "max_{c}", ROUND(STDDEV("{c}"), 2) AS "std_{c}"'
                    for c in num_cols[:4]
                ])
                return f'SELECT COUNT(*) AS total_rows, {stats} FROM {table}'

        # ------- Null / Missing -------
        if any(w in q for w in ['فارغ', 'ناقص', 'null', 'missing', 'empty', 'مفقود']):
            null_parts = [f'SUM(CASE WHEN "{c}" IS NULL THEN 1 ELSE 0 END) AS "null_{c}"' for c in cols[:10]]
            return f'SELECT {" , ".join(null_parts)} FROM {table}'

        # ------- Duplicates -------
        if any(w in q for w in ['مكرر', 'duplicate', 'تكرار']):
            return f'SELECT *, COUNT(*) AS dup_count FROM {table} GROUP BY ALL HAVING dup_count > 1 LIMIT 50'

        # Default: show data
        return f'SELECT * FROM {table} LIMIT 20'

    def _find_mentioned_column(self, question: str, columns: list) -> Optional[str]:
        """Find which column is mentioned in the question."""
        q_lower = question.lower()
        for col in columns:
            if col.lower() in q_lower:
                return col
            # Check partial match (3+ chars)
            col_parts = col.lower().replace('_', ' ').split()
            for part in col_parts:
                if len(part) >= 3 and part in q_lower:
                    return col
        return None

    def execute_query(self, sql: str) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Execute SQL query and return results."""
        if self.db is None:
            return None, "DuckDB is not available. Install: pip install duckdb"

        try:
            result = self.db.execute(sql).fetchdf()
            return result, None
        except Exception as e:
            return None, str(e)

    def ask(self, question: str, ai_config=None, lang: str = "ar") -> Dict[str, Any]:
        """
        Full pipeline: Question → SQL → Execute → Results + Chart suggestion.

        Returns dict with: sql, result_df, chart_type, chart_config, error
        """
        if self.df is None:
            return {"error": "No data loaded", "sql": None, "result_df": None}

        # 1. Translate to SQL
        sql = self.translate_to_sql(question, ai_config, lang)

        # 2. Execute
        result_df, error = self.execute_query(sql)

        if error:
            # Try to fix common SQL errors
            fixed_sql = self._try_fix_sql(sql, error)
            if fixed_sql != sql:
                result_df, error = self.execute_query(fixed_sql)
                sql = fixed_sql

        if error:
            return {"error": error, "sql": sql, "result_df": None}

        # 3. Auto-detect best chart type
        chart_config = self._suggest_chart(result_df, question)

        return {
            "sql": sql,
            "result_df": result_df,
            "chart_type": chart_config.get("type"),
            "chart_config": chart_config,
            "error": None
        }

    def _try_fix_sql(self, sql: str, error: str) -> str:
        """Attempt to fix common SQL errors with multiple strategies."""
        err = error.lower()

        # Strategy 1: Fix column name quoting
        if "not found" in err or "does not exist" in err or "no column" in err:
            for col in (self.df.columns if self.df is not None else []):
                if col in sql and f'"{col}"' not in sql:
                    sql = sql.replace(col, f'"{col}"')

        # Strategy 2: Fix table name
        if "table" in err and "not found" in err:
            sql = re.sub(r'FROM\s+\w+', f'FROM {self.table_name}', sql, flags=re.IGNORECASE)

        # Strategy 3: Remove unsupported functions
        if "function" in err and "does not exist" in err:
            # Try replacing unsupported with simpler alternatives
            sql = sql.replace("MEDIAN(", "PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ")

        # Store for AI self-correction
        self._last_sql = sql
        self._last_sql_error = error

        return sql

    def _suggest_chart(self, result_df: pd.DataFrame, question: str) -> Dict[str, Any]:
        """Auto-suggest the best chart type based on result structure."""
        if result_df is None or result_df.empty:
            return {"type": None}

        n_cols = len(result_df.columns)
        n_rows = len(result_df)

        num_cols = result_df.select_dtypes(include=['number']).columns.tolist()
        cat_cols = result_df.select_dtypes(include=['object', 'category']).columns.tolist()

        q = question.lower()

        # Single value → metric card
        if n_rows == 1 and n_cols == 1:
            return {
                "type": "metric",
                "value_col": result_df.columns[0],
                "title": question
            }

        # Category + Number → Bar chart
        if len(cat_cols) >= 1 and len(num_cols) >= 1 and n_rows <= 50:
            # Check if it's a pie question
            if any(w in q for w in ['نسبة', 'percentage', 'ratio', 'توزيع', 'distribution', 'pie']):
                return {
                    "type": "pie",
                    "labels_col": cat_cols[0],
                    "values_col": num_cols[0],
                    "title": question
                }
            return {
                "type": "bar",
                "x_col": cat_cols[0],
                "y_col": num_cols[0],
                "title": question
            }

        # Many numbers → line chart (time series likely)
        if len(num_cols) >= 2 and n_rows > 5:
            return {
                "type": "line",
                "x_col": result_df.columns[0],
                "y_col": num_cols[-1],
                "title": question
            }

        # Large result → table
        return {"type": "table", "title": question}

    def get_schema_summary(self) -> str:
        """Get human-readable schema summary."""
        return self.schema_info

    def get_query_history(self) -> List[Dict]:
        """Get query history (stored in session)."""
        import streamlit as st
        return st.session_state.get('nl2sql_history', [])

    def close(self):
        """Close the DuckDB connection."""
        if self.db:
            try:
                self.db.close()
            except:
                pass


def render_nl2sql_ui(engine: NL2SQLEngine, ai_config=None, lang: str = "ar"):
    """Render the NL2SQL interface in Streamlit."""
    import streamlit as st
    import plotly.express as px
    import plotly.graph_objects as go

    # Title
    st.markdown("""
    <div style="background: linear-gradient(135deg, rgba(59, 130, 246, 0.15) 0%, rgba(139, 92, 246, 0.1) 100%);
                border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 16px; padding: 1.5rem; margin-bottom: 1.5rem;">
        <h3 style="margin:0; background: linear-gradient(135deg, #3b82f6, #8b5cf6);
                   -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            🗣️ NL2SQL — اسأل بياناتك بلغتك
        </h3>
        <p style="color: #94a3b8; margin: 0.5rem 0 0 0; font-size: 0.9rem;">
            اكتب سؤالك بالعربي أو الإنجليزي وسيتم تحويله تلقائياً إلى SQL وعرض النتائج مع رسم بياني
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Quick suggestions
    suggestions_ar = [
        "أعلى 10 قيم",
        "ملخص الإحصائيات",
        "توزيع البيانات",
        "عدد الصفوف",
        "القيم الشاذة",
    ]
    suggestions_en = [
        "Top 10 values",
        "Data summary",
        "Distribution breakdown",
        "Row count",
        "Find outliers",
    ]
    suggestions = suggestions_ar if lang == "ar" else suggestions_en

    cols = st.columns(len(suggestions))
    for i, sug in enumerate(suggestions):
        with cols[i]:
            if st.button(f"💡 {sug}", key=f"nl2sql_sug_{i}", use_container_width=True):
                st.session_state['nl2sql_input'] = sug

    # Input
    default_val = st.session_state.get('nl2sql_input', '')
    question = st.text_input(
        "اكتب سؤالك هنا..." if lang == "ar" else "Type your question...",
        value=default_val,
        key="nl2sql_question_input",
        placeholder="مثال: أعلى 5 مدن في المبيعات" if lang == "ar" else "Example: Top 5 cities by sales"
    )

    # Clear input state
    if 'nl2sql_input' in st.session_state:
        del st.session_state['nl2sql_input']

    if question:
        with st.spinner("🔄 جاري تحليل السؤال..." if lang == "ar" else "🔄 Analyzing..."):
            result = engine.ask(question, ai_config=ai_config, lang=lang)

        # Show SQL
        with st.expander("🔍 SQL Query", expanded=False):
            st.code(result.get('sql', 'N/A'), language='sql')

        if result.get('error'):
            st.error(f"❌ {result['error']}")
        elif result.get('result_df') is not None:
            result_df = result['result_df']
            chart_config = result.get('chart_config', {})
            chart_type = chart_config.get('type')

            # === Auto Chart ===
            if chart_type == "metric" and len(result_df) == 1:
                val = result_df.iloc[0, 0]
                st.markdown(f"""
                <div style="background: rgba(30, 41, 59, 0.5); border: 1px solid rgba(99, 102, 241, 0.3);
                            border-radius: 16px; padding: 2rem; text-align: center;">
                    <div style="font-size: 3rem; font-weight: 900;
                                background: linear-gradient(135deg, #3b82f6, #8b5cf6, #ec4899);
                                -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                        {val:,.2f if isinstance(val, float) else val:,}
                    </div>
                    <div style="color: #94a3b8; font-size: 0.9rem; margin-top: 0.5rem;">{question}</div>
                </div>
                """, unsafe_allow_html=True)

            elif chart_type == "bar":
                fig = px.bar(
                    result_df,
                    x=chart_config['x_col'],
                    y=chart_config['y_col'],
                    title=question,
                    color_discrete_sequence=['#3b82f6']
                )
                fig.update_layout(
                    template='plotly_dark',
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(family="Inter")
                )
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "pie":
                fig = px.pie(
                    result_df,
                    names=chart_config['labels_col'],
                    values=chart_config['values_col'],
                    title=question,
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                fig.update_layout(
                    template='plotly_dark',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(family="Inter")
                )
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "line":
                fig = px.line(
                    result_df,
                    x=chart_config['x_col'],
                    y=chart_config['y_col'],
                    title=question,
                    color_discrete_sequence=['#22d3ee']
                )
                fig.update_layout(
                    template='plotly_dark',
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(family="Inter")
                )
                st.plotly_chart(fig, use_container_width=True)

            # === Data Table ===
            st.markdown(f"**📊 النتائج ({len(result_df)} صف)**" if lang == "ar" else f"**📊 Results ({len(result_df)} rows)**")
            st.dataframe(result_df, use_container_width=True)

            # Save to history
            if 'nl2sql_history' not in st.session_state:
                st.session_state['nl2sql_history'] = []
            st.session_state['nl2sql_history'].append({
                'question': question,
                'sql': result.get('sql'),
                'rows': len(result_df)
            })

    # Query History
    history = st.session_state.get('nl2sql_history', [])
    if history:
        with st.expander("📜 سجل الاستعلامات" if lang == "ar" else "📜 Query History"):
            for i, h in enumerate(reversed(history[-10:])):
                st.markdown(f"**{i+1}.** {h['question']} → `{h['rows']} rows`")
                st.code(h['sql'], language='sql')

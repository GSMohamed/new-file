"""
Natural Language Query (NLQ) Module
Converts natural language queries to data operations without external AI
Supports Arabic and English
"""
import re
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class NLQResult:
    """Result of natural language query parsing."""
    query_type: str  # 'aggregation', 'filter', 'sort', 'group', 'time_series', 'correlation', 'top_n'
    operation: str
    columns: List[str]
    filters: List[Dict[str, Any]]
    group_by: Optional[List[str]]
    sort_by: Optional[List[Tuple[str, str]]]
    limit: Optional[int]
    time_range: Optional[Dict[str, str]]
    confidence: float
    explanation: str


class NaturalLanguageQuery:
    """
    Process natural language queries and convert to data operations.
    Works locally without external AI APIs.
    """
    
    # Query patterns in Arabic and English
    AGGREGATION_PATTERNS = {
        'sum': [r'sum|total|اجمالي|المجموع|حاصل جمع'],
        'mean': [r'average|mean|متوسط|معدل'],
        'count': [r'count|number of|عدد|كمية'],
        'max': [r'maximum|max|highest|اكبر|اعلى|الحد الاقصى'],
        'min': [r'minimum|min|lowest|اصغر|اقل|الحد الادنى'],
        'std': [r'standard deviation|انحراف معياري'],
        'median': [r'median|وسيط'],
        'unique_count': [r'unique|distinct|مميز|فريد|منفصل']
    }
    
    TIME_PATTERNS = {
        'today': [r'today|اليوم'],
        'yesterday': [r'yesterday|الامس|امس'],
        'last_week': [r'last week|الاسبوع الماضي|اسبوع ماض'],
        'last_month': [r'last month|الشهر الماضي|شهر ماض'],
        'last_year': [r'last year|السنة الماضية|عام ماض'],
        'this_week': [r'this week|هذا الاسبوع|الاسبوع الحالي'],
        'this_month': [r'this month|هذا الشهر|الشهر الحالي'],
        'this_year': [r'this year|هذه السنة|العام الحالي'],
        'last_7_days': [r'last 7 days|past week|اخر 7 ايام|اخر اسبوع'],
        'last_30_days': [r'last 30 days|past month|اخر 30 يوم|اخر شهر'],
        'last_3_months': [r'last 3 months|past quarter|اخر 3 اشهر|الربع الاخير'],
    }
    
    FILTER_OPERATORS = {
        'equals': [r'equals|=|equal to|يساوي|=='],
        'not_equals': [r'not equal|!=|does not equal|لا يساوي|≠'],
        'greater_than': [r'greater than|>|more than|اكبر من|اكثر من|أعلى من'],
        'less_than': [r'less than|<|lesser than|اصغر من|اقل من|أقل من'],
        'greater_equal': [r'greater than or equal|>=|اكبر او يساوي'],
        'less_equal': [r'less than or equal|<=|اصغر او يساوي'],
        'contains': [r'contains|includes|يحتوي|يحتوي على|يتضمن'],
        'starts_with': [r'starts with|begins with|يبدأ ب|يبدا ب'],
        'ends_with': [r'ends with|ينتهي ب|ينتهي ب'],
        'between': [r'between|من|between|فترة|range'],
        'in': [r'in|within|في|ضمن']
    }
    
    CHART_PATTERNS = {
        'bar': [r'bar chart|bar graph|vertical bar|اعمدة|عمودي'],
        'horizontal_bar': [r'horizontal bar|اعمدة افقي'],
        'line': [r'line chart|line graph|trend|خطي|خط'],
        'pie': [r'pie chart|pie graph|دائري|فطيرة'],
        'scatter': [r'scatter plot|point chart|مبعثر|نقاط'],
        'heatmap': [r'heatmap|heat map|خريطة حرارية'],
        'area': [r'area chart|مساحي|منطقة'],
        'funnel': [r'funnel|قمعي|قمع'],
        'gauge': [r'gauge|meter|مؤشر|عداد']
    }
    
    def __init__(self):
        self.column_aliases = {}
        self.domain_context = {}
        
    def analyze_columns(self, df: pd.DataFrame):
        """Analyze DataFrame columns to understand data types and patterns."""
        analysis = {}
        
        for col in df.columns:
            col_lower = col.lower()
            
            # Detect column type
            if df[col].dtype in ['int64', 'float64']:
                if any(keyword in col_lower for keyword in ['id', 'code', 'reference']):
                    analysis[col] = 'identifier'
                elif any(keyword in col_lower for keyword in ['price', 'cost', 'amount', 'revenue', 'sales', 'total', 'sum', 'value']):
                    analysis[col] = 'metric_currency'
                elif any(keyword in col_lower for keyword in ['quantity', 'count', 'number', 'qty', 'volume']):
                    analysis[col] = 'metric_quantity'
                elif any(keyword in col_lower for keyword in ['percentage', 'rate', 'ratio', 'score']):
                    analysis[col] = 'metric_percentage'
                else:
                    analysis[col] = 'metric'
                    
            elif df[col].dtype == 'object':
                if any(keyword in col_lower for keyword in ['date', 'time', 'day', 'month', 'year']):
                    analysis[col] = 'datetime'
                elif any(keyword in col_lower for keyword in ['name', 'title', 'description']):
                    analysis[col] = 'text'
                elif df[col].nunique() / len(df) < 0.1:  # Less than 10% unique
                    analysis[col] = 'category'
                else:
                    analysis[col] = 'text'
                    
            elif df[col].dtype == 'datetime64[ns]':
                analysis[col] = 'datetime'
                
            elif df[col].dtype == 'bool':
                analysis[col] = 'boolean'
        
        self.domain_context = analysis
        return analysis
    
    def parse_query(self, query: str, df: pd.DataFrame) -> NLQResult:
        """
        Parse natural language query and convert to structured operation.
        
        Args:
            query: Natural language query (Arabic or English)
            df: DataFrame to query
            
        Returns:
            NLQResult with parsed operation
        """
        query_lower = query.lower()
        
        # Analyze columns if not done
        if not self.domain_context:
            self.analyze_columns(df)
        
        # Detect query type
        query_type = self._detect_query_type(query_lower)
        
        # Extract columns mentioned
        columns = self._extract_columns(query_lower, df)
        
        # Extract aggregation
        aggregation = self._extract_aggregation(query_lower)
        
        # Extract filters
        filters = self._extract_filters(query_lower, df)
        
        # Extract time range
        time_range = self._extract_time_range(query_lower)
        
        # Extract sorting
        sort_by = self._extract_sorting(query_lower, df)
        
        # Extract limit
        limit = self._extract_limit(query_lower)
        
        # Extract chart type
        chart_type = self._extract_chart_type(query_lower)
        
        # Build explanation
        explanation = self._build_explanation(
            query_type, aggregation, columns, filters, 
            time_range, sort_by, limit
        )
        
        # Calculate confidence
        confidence = self._calculate_confidence(
            columns, filters, aggregation, query_type
        )
        
        return NLQResult(
            query_type=query_type,
            operation=aggregation or 'select',
            columns=columns,
            filters=filters,
            group_by=None,  # Extracted from context
            sort_by=sort_by,
            limit=limit,
            time_range=time_range,
            confidence=confidence,
            explanation=explanation
        )
    
    def _detect_query_type(self, query: str) -> str:
        """Detect the type of query."""
        patterns = {
            'aggregation': [r'sum|total|average|count|max|min|اجمالي|متوسط|عدد|كم'],
            'filter': [r'where|filter|show only|only|اللي|التي|فقط'],
            'group': [r'by|group|per|each|حسب|لكل|لكل'],
            'time_series': [r'over time|trend|monthly|daily|yearly|على مدى|بمرور|شهري|يومي'],
            'correlation': [r'correlation|relationship|between|علاقة|ارتباط|بين'],
            'top_n': [r'top|best|highest|lowest|first|أعلى|أفضل|اول|اكثر|اقل'],
            'comparison': [r'compare|versus|vs|against|مقارنة|مقابل|ضد']
        }
        
        for query_type, pattern_list in patterns.items():
            for pattern in pattern_list:
                if re.search(pattern, query, re.IGNORECASE):
                    return query_type
        
        return 'select'  # Default
    
    def _extract_columns(self, query: str, df: pd.DataFrame) -> List[str]:
        """Extract column names mentioned in query."""
        columns = []
        query_lower = query.lower()
        
        for col in df.columns:
            col_lower = col.lower()
            # Direct match
            if col_lower in query_lower:
                columns.append(col)
            # Check for variations (remove spaces, underscores)
            elif col_lower.replace('_', ' ') in query_lower:
                columns.append(col)
            # Check for aliases
            elif col_lower.replace('_', '') in query_lower.replace(' ', ''):
                columns.append(col)
        
        # If no columns found, infer from context
        if not columns:
            if 'sum' in query_lower or 'total' in query_lower or 'اجمالي' in query:
                # Find numeric columns
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                if len(numeric_cols) > 0:
                    columns.append(numeric_cols[0])
        
        return columns
    
    def _extract_aggregation(self, query: str) -> Optional[str]:
        """Extract aggregation function from query."""
        for agg_type, patterns in self.AGGREGATION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    return agg_type
        return None
    
    def _extract_filters(self, query: str, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Extract filter conditions from query."""
        filters = []
        
        # Pattern: column operator value
        # Examples: "age greater than 25", "price less than 100", "status equals active"
        filter_pattern = r'(\w+)\s*(greater than|less than|equals|equal to|>|<|=|>=|<=|!=|≥|≤|يساوي|اكبر من|اصغر من|اكثر من|اقل من)\s*(\w+)'
        
        matches = re.findall(filter_pattern, query, re.IGNORECASE)
        for match in matches:
            col, operator, value = match
            
            # Find actual column name
            actual_col = self._find_column(col, df)
            if actual_col:
                # Convert value to appropriate type
                try:
                    if value.isdigit():
                        value = int(value)
                    elif value.replace('.', '', 1).isdigit():
                        value = float(value)
                except:
                    pass
                
                operator_map = {
                    'greater than': '>', '>': '>', 'اكبر من': '>', 'اكثر من': '>',
                    'less than': '<', '<': '<', 'اصغر من': '<', 'اقل من': '<',
                    'equals': '=', 'equal to': '=', '=': '=', 'يساوي': '=',
                    '>=': '>=', 'greater than or equal': '>=', 'اكبر او يساوي': '>=',
                    '<=': '<=', 'less than or equal': '<=', 'اصغر او يساوي': '<=',
                    '!=': '!=', 'not equal': '!=', 'لا يساوي': '!='
                }
                
                filters.append({
                    'column': actual_col,
                    'operator': operator_map.get(operator, '='),
                    'value': value
                })
        
        return filters
    
    def _find_column(self, col_name: str, df: pd.DataFrame) -> Optional[str]:
        """Find actual column name from partial match."""
        col_lower = col_name.lower()
        
        for col in df.columns:
            if col.lower() == col_lower:
                return col
            if col_lower in col.lower():
                return col
            # Check without underscores
            if col_lower.replace('_', '') == col.lower().replace('_', ''):
                return col
        
        return None
    
    def _extract_time_range(self, query: str) -> Optional[Dict[str, str]]:
        """Extract time range from query."""
        for time_key, patterns in self.TIME_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    return self._get_time_range_dates(time_key)
        return None
    
    def _get_time_range_dates(self, time_key: str) -> Dict[str, str]:
        """Convert time key to actual date range."""
        today = datetime.now()
        
        ranges = {
            'today': (today, today),
            'yesterday': (today - timedelta(days=1), today - timedelta(days=1)),
            'last_week': (today - timedelta(days=7), today),
            'last_month': (today - timedelta(days=30), today),
            'last_year': (today - timedelta(days=365), today),
            'this_week': (today - timedelta(days=today.weekday()), today),
            'this_month': (today.replace(day=1), today),
            'this_year': (today.replace(month=1, day=1), today),
            'last_7_days': (today - timedelta(days=7), today),
            'last_30_days': (today - timedelta(days=30), today),
            'last_3_months': (today - timedelta(days=90), today),
        }
        
        start, end = ranges.get(time_key, (today - timedelta(days=30), today))
        
        return {
            'start': start.strftime('%Y-%m-%d'),
            'end': end.strftime('%Y-%m-%d'),
            'description': time_key.replace('_', ' ')
        }
    
    def _extract_sorting(self, query: str, df: pd.DataFrame) -> Optional[List[Tuple[str, str]]]:
        """Extract sorting instructions."""
        sort_patterns = [
            r'(?:sorted |ordered |sort |order )?(?:by )?(\w+)\s*(ascending|descending|asc|desc|تصاعدي|تنازلي)',
            r'(?:ترتيب|رتب|رتبة)\s*(?:حسب)?\s*(\w+)\s*(تصاعدي|تنازلي)?'
        ]
        
        for pattern in sort_patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                col = self._find_column(match.group(1), df)
                if col:
                    order = 'desc' if any(x in match.group(2).lower() for x in ['desc', 'descending', 'تنازلي']) else 'asc'
                    return [(col, order)]
        
        return None
    
    def _extract_limit(self, query: str) -> Optional[int]:
        """Extract limit from query."""
        patterns = [
            r'(?:top|first|show)\s*(\d+)',
            r'(?:limit|اخر|اول)\s*(\d+)',
            r'(?:أعلى|أفضل)\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_chart_type(self, query: str) -> Optional[str]:
        """Extract chart type from query."""
        for chart_type, patterns in self.CHART_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    return chart_type
        return None
    
    def _build_explanation(self, query_type: str, aggregation: Optional[str],
                          columns: List[str], filters: List[Dict],
                          time_range: Optional[Dict], sort_by: Optional[List],
                          limit: Optional[int]) -> str:
        """Build human-readable explanation of the query."""
        parts = []
        
        if aggregation:
            parts.append(f"Calculate {aggregation} of {', '.join(columns)}")
        else:
            parts.append(f"Select {', '.join(columns) if columns else 'all columns'}")
        
        if filters:
            filter_desc = " and ".join([f"{f['column']} {f['operator']} {f['value']}" for f in filters])
            parts.append(f"where {filter_desc}")
        
        if time_range:
            parts.append(f"for {time_range['description']}")
        
        if sort_by:
            sort_desc = ", ".join([f"{col} {order}" for col, order in sort_by])
            parts.append(f"sorted by {sort_desc}")
        
        if limit:
            parts.append(f"showing top {limit} results")
        
        return " ".join(parts)
    
    def _calculate_confidence(self, columns: List[str], filters: List[Dict],
                            aggregation: Optional[str], query_type: str) -> float:
        """Calculate confidence score for the parsing."""
        score = 0.5  # Base score
        
        if columns:
            score += 0.2
        if filters:
            score += 0.2
        if aggregation:
            score += 0.1
        if query_type != 'select':
            score += 0.1
        
        return min(score, 1.0)
    
    def execute_query(self, nlq_result: NLQResult, df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute the parsed query on the DataFrame.
        
        Args:
            nlq_result: Parsed NLQ result
            df: DataFrame to query
            
        Returns:
            Result DataFrame
        """
        result_df = df.copy()
        
        # Apply filters
        for filter_def in nlq_result.filters:
            col = filter_def['column']
            op = filter_def['operator']
            value = filter_def['value']
            
            if op == '=':
                result_df = result_df[result_df[col] == value]
            elif op == '>':
                result_df = result_df[result_df[col] > value]
            elif op == '<':
                result_df = result_df[result_df[col] < value]
            elif op == '>=':
                result_df = result_df[result_df[col] >= value]
            elif op == '<=':
                result_df = result_df[result_df[col] <= value]
            elif op == '!=':
                result_df = result_df[result_df[col] != value]
        
        # Apply aggregation
        if nlq_result.operation != 'select' and nlq_result.columns:
            agg_funcs = {
                'sum': 'sum',
                'mean': 'mean',
                'count': 'count',
                'max': 'max',
                'min': 'min',
                'std': 'std',
                'median': 'median',
                'unique_count': 'nunique'
            }
            
            func = agg_funcs.get(nlq_result.operation, 'sum')
            
            if nlq_result.group_by:
                result_df = result_df.groupby(nlq_result.group_by)[nlq_result.columns].agg(func).reset_index()
            else:
                # Simple aggregation
                result_dict = {}
                for col in nlq_result.columns:
                    if func == 'nunique':
                        result_dict[col] = result_df[col].nunique()
                    else:
                        result_dict[col] = getattr(result_df[col], func)()
                
                result_df = pd.DataFrame([result_dict])
        
        # Apply sorting
        if nlq_result.sort_by:
            for col, order in nlq_result.sort_by:
                result_df = result_df.sort_values(by=col, ascending=(order == 'asc'))
        
        # Apply limit
        if nlq_result.limit:
            result_df = result_df.head(nlq_result.limit)
        
        return result_df
    
    def suggest_queries(self, df: pd.DataFrame, n_suggestions: int = 5) -> List[str]:
        """Generate suggested queries based on DataFrame structure."""
        suggestions = []
        
        analysis = self.analyze_columns(df)
        
        # Get column types
        metrics = [col for col, type_ in analysis.items() if 'metric' in type_]
        categories = [col for col, type_ in analysis.items() if type_ == 'category']
        dates = [col for col, type_ in analysis.items() if type_ == 'datetime']
        
        # Generate suggestions
        if metrics and categories:
            suggestions.append(f"What is the sum of {metrics[0]} by {categories[0]}?")
            suggestions.append(f"Show average {metrics[0]} for each {categories[0]}")
        
        if metrics:
            suggestions.append(f"What is the maximum {metrics[0]}?")
            suggestions.append(f"Show top 10 {metrics[0]}")
        
        if dates and metrics:
            suggestions.append(f"Show trend of {metrics[0]} over time")
        
        if len(categories) >= 2:
            suggestions.append(f"Compare {categories[0]} vs {categories[1]}")
        
        return suggestions[:n_suggestions]


# Global instance
nlq_engine = NaturalLanguageQuery()

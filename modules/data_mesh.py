"""
Data Mesh & Federation Module
Cross-database queries without ETL, virtual data marts
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading
import re


class DataSourceType(Enum):
    """Types of federated data sources."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"
    BIGQUERY = "bigquery"
    SNOWFLAKE = "snowflake"
    S3 = "s3"
    API = "api"
    LOCAL = "local"


@dataclass
class DataSource:
    """Federated data source connection."""
    source_id: str
    source_type: DataSourceType
    connection_string: str
    config: Dict[str, Any]
    is_active: bool = True
    last_checked: Optional[datetime] = None


@dataclass
class VirtualDataset:
    """Virtual dataset definition."""
    dataset_id: str
    name: str
    sources: List[str]  # Data source IDs
    join_keys: Dict[str, str]  # source_id -> key column
    transformations: List[Dict] = field(default_factory=list)
    materialized_view: Optional[str] = None
    refresh_schedule: Optional[str] = None


class QueryParser:
    """Parse and translate federated queries."""
    
    def __init__(self):
        self.source_aliases: Dict[str, str] = {}
    
    def parse(self, query: str) -> Dict[str, Any]:
        """
        Parse federated SQL-like query.
        
        Supports:
        - SELECT * FROM source1.table1 JOIN source2.table2 ON ...
        - Federated aggregations
        - Cross-source filters
        """
        parsed = {
            'select': [],
            'from': {},
            'joins': [],
            'where': None,
            'group_by': [],
            'order_by': [],
            'limit': None
        }
        
        # Extract SELECT
        select_match = re.search(r'SELECT\s+(.+?)\s+FROM', query, re.IGNORECASE)
        if select_match:
            select_part = select_match.group(1)
            if select_part.strip() == '*':
                parsed['select'] = ['*']
            else:
                parsed['select'] = [c.strip() for c in select_part.split(',')]
        
        # Extract FROM with source alias
        from_match = re.search(r'FROM\s+(\S+)(?:\s+AS\s+(\w+))?', query, re.IGNORECASE)
        if from_match:
            source_table = from_match.group(1)
            alias = from_match.group(2) or source_table
            parsed['from'] = {'source_table': source_table, 'alias': alias}
        
        # Extract JOINs
        join_pattern = r'JOIN\s+(\S+)(?:\s+AS\s+(\w+))?\s+ON\s+(.+?)(?:\s+(?:JOIN|WHERE|GROUP|ORDER|LIMIT|$))'
        joins = re.findall(join_pattern, query, re.IGNORECASE)
        for join in joins:
            parsed['joins'].append({
                'source_table': join[0],
                'alias': join[1] or join[0],
                'condition': join[2]
            })
        
        # Extract WHERE
        where_match = re.search(r'WHERE\s+(.+?)(?:\s+(?:GROUP|ORDER|LIMIT|$))', query, re.IGNORECASE)
        if where_match:
            parsed['where'] = where_match.group(1)
        
        # Extract LIMIT
        limit_match = re.search(r'LIMIT\s+(\d+)', query, re.IGNORECASE)
        if limit_match:
            parsed['limit'] = int(limit_match.group(1))
        
        return parsed


class DataMeshEngine:
    """Engine for federated data queries."""
    
    def __init__(self):
        self.data_sources: Dict[str, DataSource] = {}
        self.virtual_datasets: Dict[str, VirtualDataset] = {}
        self.query_parser = QueryParser()
        self._connection_pools: Dict[str, Any] = {}
    
    def register_source(self, source_id: str,
                       source_type: DataSourceType,
                       connection_string: str,
                       config: Dict[str, Any] = None):
        """Register a federated data source."""
        source = DataSource(
            source_id=source_id,
            source_type=source_type,
            connection_string=connection_string,
            config=config or {}
        )
        
        self.data_sources[source_id] = source
    
    def test_source(self, source_id: str) -> bool:
        """Test connection to data source."""
        source = self.data_sources.get(source_id)
        if not source:
            return False
        
        try:
            if source.source_type in [DataSourceType.POSTGRESQL, DataSourceType.MYSQL]:
                from sqlalchemy import create_engine
                engine = create_engine(source.connection_string)
                with engine.connect() as conn:
                    conn.execute("SELECT 1")
                engine.dispose()
                return True
            
            elif source.source_type == DataSourceType.MONGODB:
                from pymongo import MongoClient
                client = MongoClient(source.connection_string)
                client.server_info()
                client.close()
                return True
            
            elif source.source_type == DataSourceType.S3:
                import boto3
                s3 = boto3.client('s3')
                s3.list_buckets()
                return True
            
            else:
                return True  # Assume local/others work
        
        except Exception as e:
            print(f"Connection test failed for {source_id}: {e}")
            return False
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute federated query."""
        parsed = self.query_parser.parse(query)
        
        # Get data from primary source
        from_source = parsed['from']['source_table']
        source_id, table_name = self._parse_source_table(from_source)
        
        primary_df = self._fetch_from_source(source_id, table_name, limit=parsed.get('limit'))
        
        # Execute JOINs
        for join in parsed['joins']:
            join_source_table = join['source_table']
            join_source_id, join_table = self._parse_source_table(join_source_table)
            
            join_df = self._fetch_from_source(join_source_id, join_table)
            
            # Parse join condition
            condition = join['condition']
            left_col, right_col = self._parse_join_condition(condition)
            
            # Perform join
            primary_df = primary_df.merge(
                join_df,
                left_on=left_col,
                right_on=right_col,
                how='inner',
                suffixes=('', f'_{join_source_id}')
            )
        
        # Apply WHERE filter (simple implementation)
        if parsed['where']:
            try:
                primary_df = primary_df.query(parsed['where'])
            except Exception as e:
                print(f"Filter error: {e}")
        
        # Select columns
        if parsed['select'] and parsed['select'] != ['*']:
            available_cols = [c for c in parsed['select'] if c in primary_df.columns]
            if available_cols:
                primary_df = primary_df[available_cols]
        
        return primary_df
    
    def _parse_source_table(self, source_table: str) -> Tuple[str, str]:
        """Parse source.table notation."""
        if '.' in source_table:
            parts = source_table.split('.')
            return parts[0], parts[1]
        return 'local', source_table
    
    def _parse_join_condition(self, condition: str) -> Tuple[str, str]:
        """Parse join condition like 'a.id = b.user_id'."""
        # Simple parsing: assumes format table1.col = table2.col
        parts = condition.replace('=', ' ').split()
        if len(parts) >= 2:
            left = parts[0].split('.')[-1]  # Get column name
            right = parts[1].split('.')[-1]
            return left, right
        return 'id', 'id'
    
    def _fetch_from_source(self, source_id: str, table_name: str,
                          limit: Optional[int] = None) -> pd.DataFrame:
        """Fetch data from specific source."""
        source = self.data_sources.get(source_id)
        
        if not source:
            # Try local
            if source_id == 'local':
                # Try to load from global datasets
                return pd.DataFrame()  # Empty for now
            raise ValueError(f"Source {source_id} not found")
        
        try:
            if source.source_type in [DataSourceType.POSTGRESQL, DataSourceType.MYSQL]:
                from sqlalchemy import create_engine
                engine = create_engine(source.connection_string)
                
                query = f"SELECT * FROM {table_name}"
                if limit:
                    query += f" LIMIT {limit}"
                
                df = pd.read_sql(query, engine)
                engine.dispose()
                return df
            
            elif source.source_type == DataSourceType.MONGODB:
                from pymongo import MongoClient
                client = MongoClient(source.connection_string)
                db = client[source.config.get('database')]
                collection = db[table_name]
                
                cursor = collection.find()
                if limit:
                    cursor = cursor.limit(limit)
                
                df = pd.DataFrame(list(cursor))
                client.close()
                return df
            
            elif source.source_type == DataSourceType.S3:
                import boto3
                s3 = boto3.client('s3')
                bucket = source.config.get('bucket')
                
                # Assume CSV format
                obj = s3.get_object(Bucket=bucket, Key=table_name)
                df = pd.read_csv(obj['Body'])
                
                if limit:
                    df = df.head(limit)
                
                return df
            
            else:
                return pd.DataFrame()
        
        except Exception as e:
            print(f"Error fetching from {source_id}: {e}")
            return pd.DataFrame()
    
    def create_virtual_dataset(self, dataset_id: str, name: str,
                              sources: List[str],
                              join_keys: Dict[str, str]) -> VirtualDataset:
        """Create virtual dataset from multiple sources."""
        vds = VirtualDataset(
            dataset_id=dataset_id,
            name=name,
            sources=sources,
            join_keys=join_keys
        )
        
        self.virtual_datasets[dataset_id] = vds
        return vds
    
    def query_virtual_dataset(self, dataset_id: str) -> pd.DataFrame:
        """Query a virtual dataset."""
        vds = self.virtual_datasets.get(dataset_id)
        if not vds:
            raise ValueError(f"Virtual dataset {dataset_id} not found")
        
        # Fetch from all sources
        dataframes = {}
        for source_id in vds.sources:
            # Get table name from source mapping
            table_name = vds.join_keys.get(source_id, 'data')
            df = self._fetch_from_source(source_id, table_name)
            dataframes[source_id] = df
        
        # Join all dataframes
        if not dataframes:
            return pd.DataFrame()
        
        result = list(dataframes.values())[0]
        first_source = vds.sources[0]
        
        for i, source_id in enumerate(vds.sources[1:], 1):
            join_key = vds.join_keys.get(source_id)
            first_key = vds.join_keys.get(first_source)
            
            if join_key and first_key:
                result = result.merge(
                    dataframes[source_id],
                    left_on=first_key,
                    right_on=join_key,
                    how='outer',
                    suffixes=('', f'_{source_id}')
                )
        
        return result


class VirtualDataMart:
    """Create virtual data marts without physical ETL."""
    
    def __init__(self, mesh_engine: DataMeshEngine):
        self.mesh = mesh_engine
        self.marts: Dict[str, Dict] = {}
    
    def create_mart(self, mart_id: str, name: str,
                   definition: Dict[str, Any]) -> Dict:
        """
        Create virtual data mart.
        
        Definition example:
        {
            'fact_table': {'source': 'sales_db', 'table': 'transactions'},
            'dimensions': [
                {'source': 'crm_db', 'table': 'customers', 'join_key': 'customer_id'},
                {'source': 'product_db', 'table': 'products', 'join_key': 'product_id'}
            ],
            'measures': ['revenue', 'quantity'],
            'dimensions_select': ['customer_name', 'product_name', 'date']
        }
        """
        mart = {
            'id': mart_id,
            'name': name,
            'definition': definition,
            'created_at': datetime.now(),
            'last_refresh': None
        }
        
        self.marts[mart_id] = mart
        return mart
    
    def query_mart(self, mart_id: str,
                  filters: Dict[str, Any] = None) -> pd.DataFrame:
        """Query virtual data mart."""
        mart = self.marts.get(mart_id)
        if not mart:
            raise ValueError(f"Mart {mart_id} not found")
        
        defn = mart['definition']
        
        # Get fact table
        fact = defn['fact_table']
        fact_df = self.mesh._fetch_from_source(fact['source'], fact['table'])
        
        # Join dimensions
        for dim in defn.get('dimensions', []):
            dim_df = self.mesh._fetch_from_source(dim['source'], dim['table'])
            
            fact_df = fact_df.merge(
                dim_df,
                left_on=dim['join_key'],
                right_on=dim.get('join_key', dim['join_key']),
                how='left',
                suffixes=('', f'_{dim["source"]}')
            )
        
        # Apply filters
        if filters:
            for col, value in filters.items():
                if col in fact_df.columns:
                    fact_df = fact_df[fact_df[col] == value]
        
        # Select columns
        cols = defn.get('measures', []) + defn.get('dimensions_select', [])
        available_cols = [c for c in cols if c in fact_df.columns]
        
        if available_cols:
            fact_df = fact_df[available_cols]
        
        mart['last_refresh'] = datetime.now()
        
        return fact_df
    
    def get_mart_schema(self, mart_id: str) -> Dict[str, str]:
        """Get schema of virtual data mart."""
        mart = self.marts.get(mart_id)
        if not mart:
            return {}
        
        defn = mart['definition']
        schema = {}
        
        # Get fact schema
        fact = defn['fact_table']
        fact_df = self.mesh._fetch_from_source(fact['source'], fact['table'])
        for col in fact_df.columns:
            schema[col] = str(fact_df[col].dtype)
        
        return schema


# Global instances
data_mesh = DataMeshEngine()
virtual_mart = VirtualDataMart(data_mesh)


# Convenience functions
def register_database_source(source_id: str, db_type: str,
                            host: str, database: str,
                            username: str, password: str):
    """Quick function to register database source."""
    if db_type == 'postgresql':
        conn_str = f"postgresql://{username}:{password}@{host}:5432/{database}"
        source_type = DataSourceType.POSTGRESQL
    elif db_type == 'mysql':
        conn_str = f"mysql+pymysql://{username}:{password}@{host}:3306/{database}"
        source_type = DataSourceType.MYSQL
    else:
        raise ValueError(f"Unsupported database type: {db_type}")
    
    data_mesh.register_source(source_id, source_type, conn_str)


def federated_query(query: str) -> pd.DataFrame:
    """Quick function for federated query."""
    return data_mesh.execute_query(query)


def create_virtual_mart(mart_id: str, name: str, definition: Dict) -> Dict:
    """Quick function to create virtual data mart."""
    return virtual_mart.create_mart(mart_id, name, definition)

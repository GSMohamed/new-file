"""
Advanced Data Connectors Module
Provides connectors for BigQuery, MongoDB, MySQL, and other data sources
"""
import os
import json
import pandas as pd
from typing import Dict, List, Optional, Any, Iterator
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ConnectionConfig:
    """Base configuration for database connections."""
    name: str
    host: Optional[str] = None
    port: Optional[int] = None
    username: Optional[str] = None
    password: Optional[str] = None
    database: Optional[str] = None
    extras: Dict[str, Any] = None


class DataConnector(ABC):
    """Abstract base class for data connectors."""
    
    def __init__(self, config: ConnectionConfig):
        self.config = config
        self.connection = None
    
    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to data source."""
        pass
    
    @abstractmethod
    def disconnect(self):
        """Close connection."""
        pass
    
    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Test if connection is working."""
        pass
    
    @abstractmethod
    def get_tables(self) -> List[str]:
        """Get list of available tables/collections."""
        pass
    
    @abstractmethod
    def get_schema(self, table_name: str) -> Dict[str, str]:
        """Get schema for a specific table."""
        pass
    
    @abstractmethod
    def query(self, query: str, params: Optional[Dict] = None, 
              limit: Optional[int] = None) -> pd.DataFrame:
        """Execute query and return results as DataFrame."""
        pass
    
    @abstractmethod
    def sample(self, table_name: str, n: int = 1000) -> pd.DataFrame:
        """Get sample data from table."""
        pass


class MySQLConnector(DataConnector):
    """MySQL/MariaDB connector."""
    
    def __init__(self, config: ConnectionConfig):
        super().__init__(config)
        self.engine = None
    
    def connect(self) -> bool:
        try:
            import pymysql
            from sqlalchemy import create_engine
            
            connection_string = f"mysql+pymysql://{self.config.username}:{self.config.password}@{self.config.host}:{self.config.port}/{self.config.database}"
            
            # Add SSL if configured
            if self.config.extras and self.config.extras.get('ssl'):
                connection_string += "?ssl_ca=/path/to/ca.pem"
            
            self.engine = create_engine(connection_string, pool_pre_ping=True)
            self.connection = self.engine.connect()
            return True
            
        except Exception as e:
            print(f"MySQL connection failed: {e}")
            return False
    
    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def test_connection(self) -> tuple[bool, str]:
        try:
            if not self.connection:
                self.connect()
            result = self.connection.execute("SELECT 1")
            return True, "MySQL connection successful"
        except Exception as e:
            return False, f"MySQL connection failed: {str(e)}"
    
    def get_tables(self) -> List[str]:
        query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = DATABASE()
        """
        df = pd.read_sql(query, self.connection)
        return df['table_name'].tolist()
    
    def get_schema(self, table_name: str) -> Dict[str, str]:
        query = f"""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = '{table_name}' AND table_schema = DATABASE()
        """
        df = pd.read_sql(query, self.connection)
        return dict(zip(df['column_name'], df['data_type']))
    
    def query(self, query: str, params: Optional[Dict] = None, 
              limit: Optional[int] = None) -> pd.DataFrame:
        if limit:
            query += f" LIMIT {limit}"
        return pd.read_sql(query, self.connection, params=params)
    
    def sample(self, table_name: str, n: int = 1000) -> pd.DataFrame:
        query = f"SELECT * FROM {table_name} LIMIT {n}"
        return pd.read_sql(query, self.connection)


class MongoDBConnector(DataConnector):
    """MongoDB connector for NoSQL data."""
    
    def __init__(self, config: ConnectionConfig):
        super().__init__(config)
        self.client = None
        self.db = None
    
    def connect(self) -> bool:
        try:
            from pymongo import MongoClient
            
            # Build connection string
            if self.config.username and self.config.password:
                uri = f"mongodb://{self.config.username}:{self.config.password}@{self.config.host}:{self.config.port}/{self.config.database}"
            else:
                uri = f"mongodb://{self.config.host}:{self.config.port}"
            
            self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            self.db = self.client[self.config.database]
            
            # Test connection
            self.client.server_info()
            return True
            
        except Exception as e:
            print(f"MongoDB connection failed: {e}")
            return False
    
    def disconnect(self):
        if self.client:
            self.client.close()
            self.client = None
            self.db = None
    
    def test_connection(self) -> tuple[bool, str]:
        try:
            if not self.client:
                self.connect()
            self.client.server_info()
            return True, "MongoDB connection successful"
        except Exception as e:
            return False, f"MongoDB connection failed: {str(e)}"
    
    def get_tables(self) -> List[str]:
        """Get list of collections."""
        return self.db.list_collection_names()
    
    def get_schema(self, table_name: str) -> Dict[str, str]:
        """Infer schema from sample documents."""
        collection = self.db[table_name]
        sample = collection.find_one()
        
        if not sample:
            return {}
        
        schema = {}
        for key, value in sample.items():
            schema[key] = type(value).__name__
        
        return schema
    
    def query(self, query: str, params: Optional[Dict] = None, 
              limit: Optional[int] = None) -> pd.DataFrame:
        """
        Query MongoDB using aggregation pipeline or find.
        
        Args:
            query: Collection name or JSON aggregation pipeline
            params: Filter criteria
            limit: Maximum documents to return
        """
        try:
            # Try to parse as JSON pipeline
            pipeline = json.loads(query)
            collection = self.db[params.get('collection', 'data')]
            
            if limit:
                pipeline.append({"$limit": limit})
            
            cursor = collection.aggregate(pipeline)
            return pd.DataFrame(list(cursor))
            
        except json.JSONDecodeError:
            # Treat as collection name with filter
            collection = self.db[query]
            cursor = collection.find(params or {}, limit=limit)
            return pd.DataFrame(list(cursor))
    
    def sample(self, table_name: str, n: int = 1000) -> pd.DataFrame:
        collection = self.db[table_name]
        cursor = collection.aggregate([{"$sample": {"size": n}}])
        return pd.DataFrame(list(cursor))
    
    def flatten_nested(self, df: pd.DataFrame, sep: str = '.') -> pd.DataFrame:
        """Flatten nested JSON documents."""
        def flatten_dict(d, parent_key='', sep='.'):
            items = []
            for k, v in d.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                if isinstance(v, dict):
                    items.extend(flatten_dict(v, new_key, sep=sep).items())
                else:
                    items.append((new_key, v))
            return dict(items)
        
        flattened = []
        for _, row in df.iterrows():
            if isinstance(row, dict):
                flattened.append(flatten_dict(row))
            else:
                flattened.append(row)
        
        return pd.DataFrame(flattened)


class BigQueryConnector(DataConnector):
    """Google BigQuery connector."""
    
    def __init__(self, config: ConnectionConfig):
        super().__init__(config)
        self.client = None
    
    def connect(self) -> bool:
        try:
            from google.cloud import bigquery
            
            # Use service account or ADC
            if self.config.extras and self.config.extras.get('credentials_path'):
                self.client = bigquery.Client.from_service_account_json(
                    self.config.extras['credentials_path']
                )
            else:
                self.client = bigquery.Client(project=self.config.extras.get('project_id'))
            
            return True
            
        except Exception as e:
            print(f"BigQuery connection failed: {e}")
            return False
    
    def disconnect(self):
        self.client = None
    
    def test_connection(self) -> tuple[bool, str]:
        try:
            if not self.client:
                self.connect()
            # Try a simple query
            query = "SELECT 1 as test"
            self.client.query(query).result()
            return True, "BigQuery connection successful"
        except Exception as e:
            return False, f"BigQuery connection failed: {str(e)}"
    
    def get_tables(self) -> List[str]:
        """Get tables in dataset."""
        dataset_ref = f"{self.client.project}.{self.config.database}"
        tables = self.client.list_tables(dataset_ref)
        return [table.table_id for table in tables]
    
    def get_schema(self, table_name: str) -> Dict[str, str]:
        """Get BigQuery table schema."""
        table_ref = f"{self.client.project}.{self.config.database}.{table_name}"
        table = self.client.get_table(table_ref)
        
        schema = {}
        for field in table.schema:
            schema[field.name] = field.field_type
        
        return schema
    
    def query(self, query: str, params: Optional[Dict] = None, 
              limit: Optional[int] = None) -> pd.DataFrame:
        """Execute BigQuery SQL query."""
        if limit:
            query += f" LIMIT {limit}"
        
        job_config = None
        if params:
            from google.cloud.bigquery import QueryJobConfig
            job_config = QueryJobConfig(query_parameters=params)
        
        query_job = self.client.query(query, job_config=job_config)
        return query_job.to_dataframe()
    
    def sample(self, table_name: str, n: int = 1000) -> pd.DataFrame:
        """Get random sample from BigQuery table."""
        query = f"""
            SELECT * 
            FROM `{self.client.project}.{self.config.database}.{table_name}`
            TABLESAMPLE SYSTEM (10 PERCENT)
            LIMIT {n}
        """
        return self.client.query(query).to_dataframe()
    
    def estimate_query_cost(self, query: str) -> Dict[str, Any]:
        """Estimate cost of BigQuery query."""
        job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
        query_job = self.client.query(query, job_config=job_config)
        
        # Get estimated bytes processed
        estimated_bytes = query_job.total_bytes_processed
        estimated_gb = estimated_bytes / (1024 ** 3)
        
        # Approximate cost (BigQuery pricing)
        cost_per_tb = 5.0  # $5 per TB
        estimated_cost = (estimated_bytes / (1024 ** 4)) * cost_per_tb
        
        return {
            'estimated_bytes': estimated_bytes,
            'estimated_gb': round(estimated_gb, 2),
            'estimated_cost_usd': round(estimated_cost, 4),
            'is_cache_hit': query_job.cache_hit
        }


class SalesforceConnector(DataConnector):
    """Salesforce CRM connector."""
    
    def __init__(self, config: ConnectionConfig):
        super().__init__(config)
        self.sf = None
    
    def connect(self) -> bool:
        try:
            from simple_salesforce import Salesforce
            
            # Connect using OAuth or username/password
            if self.config.extras and self.config.extras.get('consumer_key'):
                # OAuth connection
                self.sf = Salesforce(
                    instance_url=self.config.extras.get('instance_url'),
                    session_id=self.config.extras.get('access_token')
                )
            else:
                # Username/password
                self.sf = Salesforce(
                    username=self.config.username,
                    password=self.config.password,
                    security_token=self.config.extras.get('security_token'),
                    domain=self.config.extras.get('domain', 'login')
                )
            
            return True
            
        except Exception as e:
            print(f"Salesforce connection failed: {e}")
            return False
    
    def disconnect(self):
        self.sf = None
    
    def test_connection(self) -> tuple[bool, str]:
        try:
            if not self.sf:
                self.connect()
            # Try to get user info
            self.sf.query("SELECT Id FROM User LIMIT 1")
            return True, "Salesforce connection successful"
        except Exception as e:
            return False, f"Salesforce connection failed: {str(e)}"
    
    def get_tables(self) -> List[str]:
        """Get list of Salesforce objects."""
        describe = self.sf.describe()
        return [obj['name'] for obj in describe['sobjects']]
    
    def get_schema(self, table_name: str) -> Dict[str, str]:
        """Get object schema."""
        obj = getattr(self.sf, table_name)
        describe = obj.describe()
        
        schema = {}
        for field in describe['fields']:
            schema[field['name']] = field['type']
        
        return schema
    
    def query(self, query: str, params: Optional[Dict] = None, 
              limit: Optional[int] = None) -> pd.DataFrame:
        """Execute SOQL query."""
        if limit:
            query = query.replace("LIMIT", f"LIMIT {limit}")
        
        result = self.sf.query_all(query)
        records = result.get('records', [])
        
        # Remove attributes field
        for record in records:
            record.pop('attributes', None)
        
        return pd.DataFrame(records)
    
    def sample(self, table_name: str, n: int = 1000) -> pd.DataFrame:
        """Get sample from Salesforce object."""
        query = f"SELECT * FROM {table_name} LIMIT {n}"
        return self.query(query)


class GoogleAnalyticsConnector(DataConnector):
    """Google Analytics 4 connector."""
    
    def __init__(self, config: ConnectionConfig):
        super().__init__(config)
        self.client = None
        self.property_id = None
    
    def connect(self) -> bool:
        try:
            from google.analytics.data_v1beta import BetaAnalyticsDataClient
            from google.analytics.data_v1beta.types import (
                DateRange, Dimension, Metric, RunReportRequest
            )
            
            if self.config.extras and self.config.extras.get('credentials_path'):
                from google.oauth2 import service_account
                credentials = service_account.Credentials.from_service_account_file(
                    self.config.extras['credentials_path']
                )
                self.client = BetaAnalyticsDataClient(credentials=credentials)
            else:
                self.client = BetaAnalyticsDataClient()
            
            self.property_id = self.config.extras.get('property_id')
            return True
            
        except Exception as e:
            print(f"GA4 connection failed: {e}")
            return False
    
    def disconnect(self):
        self.client = None
    
    def test_connection(self) -> tuple[bool, str]:
        try:
            if not self.client:
                self.connect()
            # Try to get metadata
            self.client.get_metadata(name=f"properties/{self.property_id}/metadata")
            return True, "GA4 connection successful"
        except Exception as e:
            return False, f"GA4 connection failed: {str(e)}"
    
    def get_tables(self) -> List[str]:
        """Get available dimensions and metrics."""
        metadata = self.client.get_metadata(name=f"properties/{self.property_id}/metadata")
        dimensions = [dim.api_name for dim in metadata.dimensions]
        return dimensions
    
    def query(self, start_date: str, end_date: str, 
              dimensions: List[str], metrics: List[str]) -> pd.DataFrame:
        """Query GA4 data."""
        from google.analytics.data_v1beta.types import (
            DateRange, Dimension, Metric, RunReportRequest
        )
        
        request = RunReportRequest(
            property=f"properties/{self.property_id}",
            date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
            dimensions=[Dimension(name=d) for d in dimensions],
            metrics=[Metric(name=m) for m in metrics]
        )
        
        response = self.client.run_report(request)
        
        # Convert to DataFrame
        data = []
        for row in response.rows:
            record = {}
            for i, dim in enumerate(row.dimension_values):
                record[dimensions[i]] = dim.value
            for i, metric in enumerate(row.metric_values):
                record[metrics[i]] = metric.value
            data.append(record)
        
        return pd.DataFrame(data)
    
    def sample(self, table_name: str, n: int = 1000) -> pd.DataFrame:
        """Get sample GA4 data (last 7 days)."""
        from datetime import timedelta
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        
        return self.query(
            start_date=start_date,
            end_date=end_date,
            dimensions=['date', 'country'],
            metrics=['sessions', 'users', 'pageviews']
        )


class ConnectorFactory:
    """Factory for creating data connectors."""
    
    CONNECTORS = {
        'mysql': MySQLConnector,
        'mariadb': MySQLConnector,
        'mongodb': MongoDBConnector,
        'bigquery': BigQueryConnector,
        'salesforce': SalesforceConnector,
        'googleanalytics': GoogleAnalyticsConnector
    }
    
    @classmethod
    def create_connector(cls, connector_type: str, config: ConnectionConfig) -> DataConnector:
        """Create connector instance."""
        connector_class = cls.CONNECTORS.get(connector_type.lower())
        if not connector_class:
            raise ValueError(f"Unknown connector type: {connector_type}")
        
        return connector_class(config)
    
    @classmethod
    def list_available_connectors(cls) -> List[str]:
        """List available connector types."""
        return list(cls.CONNECTORS.keys())


class ConnectionManager:
    """Manages multiple data connections."""
    
    def __init__(self):
        self.connections = {}
        self.connection_history = []
    
    def add_connection(self, name: str, connector_type: str, 
                       config: ConnectionConfig) -> DataConnector:
        """Add and test new connection."""
        connector = ConnectorFactory.create_connector(connector_type, config)
        
        success, message = connector.test_connection()
        if not success:
            raise ConnectionError(f"Connection failed: {message}")
        
        self.connections[name] = {
            'connector': connector,
            'type': connector_type,
            'config': config,
            'created_at': datetime.now()
        }
        
        self.connection_history.append({
            'action': 'created',
            'name': name,
            'type': connector_type,
            'timestamp': datetime.now()
        })
        
        return connector
    
    def get_connection(self, name: str) -> DataConnector:
        """Get existing connection."""
        if name not in self.connections:
            raise ValueError(f"Connection '{name}' not found")
        
        return self.connections[name]['connector']
    
    def remove_connection(self, name: str):
        """Remove and close connection."""
        if name in self.connections:
            self.connections[name]['connector'].disconnect()
            del self.connections[name]
    
    def list_connections(self) -> List[Dict]:
        """List all connections."""
        return [
            {
                'name': name,
                'type': info['type'],
                'database': info['config'].database,
                'created_at': info['created_at']
            }
            for name, info in self.connections.items()
        ]
    
    def get_connection_stats(self) -> Dict:
        """Get connection statistics."""
        return {
            'total_connections': len(self.connections),
            'by_type': {},
            'recent_activity': self.connection_history[-10:]
        }


# Global instance
connection_manager = ConnectionManager()

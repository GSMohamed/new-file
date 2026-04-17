"""
Data Catalog Auto-Discovery Module
Auto-scan databases and cloud storage for metadata extraction
"""
import pandas as pd
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading
import schedule
import time


class DataSourceType(Enum):
    """Types of data sources."""
    DATABASE = "database"
    WAREHOUSE = "warehouse"
    CLOUD_STORAGE = "cloud_storage"
    API = "api"
    FILE_SYSTEM = "file_system"
    STREAM = "stream"


@dataclass
class DiscoveredDataset:
    """Discovered dataset metadata."""
    source_id: str
    source_type: DataSourceType
    dataset_name: str
    schema: Dict[str, str]
    row_count: Optional[int]
    size_bytes: Optional[int]
    last_modified: Optional[datetime]
    popularity_score: float = 0.0
    quality_score: float = 0.0
    tags: List[str] = field(default_factory=list)
    sample_data: Optional[List[Dict]] = None
    discovered_at: datetime = field(default_factory=datetime.now)


class DataSourceScanner:
    """Base class for data source scanners."""
    
    def __init__(self, source_type: DataSourceType):
        self.source_type = source_type
    
    def scan(self, connection_params: Dict[str, Any]) -> List[DiscoveredDataset]:
        """Scan data source and return discovered datasets."""
        raise NotImplementedError
    
    def test_connection(self, connection_params: Dict[str, Any]) -> bool:
        """Test if connection parameters are valid."""
        raise NotImplementedError


class DatabaseScanner(DataSourceScanner):
    """Scan relational databases."""
    
    def __init__(self):
        super().__init__(DataSourceType.DATABASE)
    
    def scan(self, connection_params: Dict[str, Any]) -> List[DiscoveredDataset]:
        """Scan database for tables."""
        discovered = []
        
        try:
            from sqlalchemy import create_engine, MetaData, inspect
            
            # Build connection string
            conn_str = self._build_connection_string(connection_params)
            engine = create_engine(conn_str)
            
            inspector = inspect(engine)
            
            # Get all tables
            for table_name in inspector.get_table_names():
                try:
                    # Get columns
                    columns = inspector.get_columns(table_name)
                    schema = {col['name']: str(col['type']) for col in columns}
                    
                    # Get row count (approximate)
                    with engine.connect() as conn:
                        result = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
                        row_count = result.scalar()
                    
                    # Get sample data
                    sample_query = f"SELECT * FROM {table_name} LIMIT 5"
                    sample_df = pd.read_sql(sample_query, engine)
                    sample_data = sample_df.to_dict('records')
                    
                    dataset = DiscoveredDataset(
                        source_id=connection_params.get('name', 'unknown'),
                        source_type=DataSourceType.DATABASE,
                        dataset_name=table_name,
                        schema=schema,
                        row_count=row_count,
                        size_bytes=None,
                        last_modified=None,
                        sample_data=sample_data
                    )
                    
                    discovered.append(dataset)
                    
                except Exception as e:
                    print(f"Error scanning table {table_name}: {e}")
            
            engine.dispose()
            
        except Exception as e:
            print(f"Error scanning database: {e}")
        
        return discovered
    
    def _build_connection_string(self, params: Dict) -> str:
        """Build SQLAlchemy connection string."""
        db_type = params.get('type', 'postgresql')
        host = params.get('host', 'localhost')
        port = params.get('port', 5432)
        database = params.get('database')
        username = params.get('username')
        password = params.get('password')
        
        if db_type == 'postgresql':
            return f"postgresql://{username}:{password}@{host}:{port}/{database}"
        elif db_type == 'mysql':
            return f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
        elif db_type == 'sqlite':
            return f"sqlite:///{database}"
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
    
    def test_connection(self, connection_params: Dict[str, Any]) -> bool:
        """Test database connection."""
        try:
            from sqlalchemy import create_engine
            conn_str = self._build_connection_string(connection_params)
            engine = create_engine(conn_str)
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            engine.dispose()
            return True
        except:
            return False


class CloudStorageScanner(DataSourceScanner):
    """Scan cloud storage (S3, GCS, Azure Blob)."""
    
    def __init__(self):
        super().__init__(DataSourceType.CLOUD_STORAGE)
    
    def scan(self, connection_params: Dict[str, Any]) -> List[DiscoveredDataset]:
        """Scan cloud storage buckets."""
        discovered = []
        provider = connection_params.get('provider', 's3')
        
        try:
            if provider == 's3':
                import boto3
                
                s3 = boto3.client(
                    's3',
                    aws_access_key_id=connection_params.get('access_key'),
                    aws_secret_access_key=connection_params.get('secret_key'),
                    region_name=connection_params.get('region', 'us-east-1')
                )
                
                bucket = connection_params.get('bucket')
                prefix = connection_params.get('prefix', '')
                
                # List objects
                paginator = s3.get_paginator('list_objects_v2')
                
                for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
                    for obj in page.get('Contents', []):
                        key = obj['Key']
                        
                        # Only process data files
                        if key.endswith(('.csv', '.parquet', '.json', '.xlsx')):
                            dataset = DiscoveredDataset(
                                source_id=f"s3://{bucket}/{key}",
                                source_type=DataSourceType.CLOUD_STORAGE,
                                dataset_name=key.split('/')[-1],
                                schema={},  # Would infer from file
                                row_count=None,
                                size_bytes=obj['Size'],
                                last_modified=obj['LastModified'],
                                tags=['s3', provider]
                            )
                            discovered.append(dataset)
            
            elif provider == 'gcs':
                from google.cloud import storage
                
                client = storage.Client()
                bucket = client.get_bucket(connection_params.get('bucket'))
                
                for blob in bucket.list_blobs(prefix=connection_params.get('prefix', '')):
                    if blob.name.endswith(('.csv', '.parquet', '.json')):
                        dataset = DiscoveredDataset(
                            source_id=f"gs://{bucket.name}/{blob.name}",
                            source_type=DataSourceType.CLOUD_STORAGE,
                            dataset_name=blob.name.split('/')[-1],
                            schema={},
                            row_count=None,
                            size_bytes=blob.size,
                            last_modified=blob.updated,
                            tags=['gcs', provider]
                        )
                        discovered.append(dataset)
        
        except Exception as e:
            print(f"Error scanning cloud storage: {e}")
        
        return discovered
    
    def test_connection(self, connection_params: Dict[str, Any]) -> bool:
        """Test cloud storage connection."""
        try:
            provider = connection_params.get('provider', 's3')
            
            if provider == 's3':
                import boto3
                s3 = boto3.client(
                    's3',
                    aws_access_key_id=connection_params.get('access_key'),
                    aws_secret_access_key=connection_params.get('secret_key')
                )
                s3.list_buckets()
                return True
            
            elif provider == 'gcs':
                from google.cloud import storage
                client = storage.Client()
                list(client.list_buckets(max_results=1))
                return True
            
        except:
            pass
        
        return False


class AutoDiscoveryEngine:
    """Main auto-discovery engine."""
    
    def __init__(self):
        self.scanners: Dict[DataSourceType, DataSourceScanner] = {
            DataSourceType.DATABASE: DatabaseScanner(),
            DataSourceType.CLOUD_STORAGE: CloudStorageScanner()
        }
        self.discovered_datasets: List[DiscoveredDataset] = []
        self.data_sources: Dict[str, Dict] = {}
        self._scan_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def register_data_source(self, source_id: str,
                            source_type: DataSourceType,
                            connection_params: Dict[str, Any],
                            scan_schedule: str = None):
        """
        Register a data source for auto-discovery.
        
        Args:
            source_id: Unique identifier for the source
            source_type: Type of data source
            connection_params: Connection parameters
            scan_schedule: Cron-like schedule for scanning (optional)
        """
        self.data_sources[source_id] = {
            'id': source_id,
            'type': source_type,
            'connection_params': connection_params,
            'schedule': scan_schedule,
            'last_scan': None,
            'status': 'registered'
        }
    
    def scan_source(self, source_id: str) -> List[DiscoveredDataset]:
        """Manually scan a specific data source."""
        if source_id not in self.data_sources:
            raise ValueError(f"Source {source_id} not found")
        
        source = self.data_sources[source_id]
        scanner = self.scanners.get(source['type'])
        
        if not scanner:
            raise ValueError(f"No scanner available for type {source['type']}")
        
        # Test connection first
        if not scanner.test_connection(source['connection_params']):
            source['status'] = 'connection_failed'
            return []
        
        # Perform scan
        discovered = scanner.scan(source['connection_params'])
        
        # Update source status
        source['last_scan'] = datetime.now()
        source['status'] = 'active'
        source['discovered_count'] = len(discovered)
        
        # Add to global catalog
        for dataset in discovered:
            dataset.source_id = source_id
            self.discovered_datasets.append(dataset)
        
        return discovered
    
    def scan_all_sources(self) -> Dict[str, List[DiscoveredDataset]]:
        """Scan all registered data sources."""
        results = {}
        
        for source_id in self.data_sources:
            try:
                discovered = self.scan_source(source_id)
                results[source_id] = discovered
            except Exception as e:
                results[source_id] = []
                print(f"Error scanning {source_id}: {e}")
        
        return results
    
    def start_auto_scan(self, interval_hours: int = 24):
        """Start automatic scanning on schedule."""
        def scan_loop():
            while not self._stop_event.is_set():
                self.scan_all_sources()
                time.sleep(interval_hours * 3600)
        
        self._scan_thread = threading.Thread(target=scan_loop, daemon=True)
        self._scan_thread.start()
    
    def stop_auto_scan(self):
        """Stop automatic scanning."""
        self._stop_event.set()
    
    def search_datasets(self, query: str,
                       source_type: DataSourceType = None) -> List[DiscoveredDataset]:
        """Search discovered datasets."""
        query_lower = query.lower()
        
        results = []
        for dataset in self.discovered_datasets:
            # Filter by source type
            if source_type and dataset.source_type != source_type:
                continue
            
            # Search in name and schema
            if (query_lower in dataset.dataset_name.lower() or
                any(query_lower in col.lower() for col in dataset.schema.keys())):
                results.append(dataset)
        
        return results
    
    def get_catalog_summary(self) -> Dict[str, Any]:
        """Get summary of data catalog."""
        by_type = {}
        for dataset in self.discovered_datasets:
            t = dataset.source_type.value
            if t not in by_type:
                by_type[t] = 0
            by_type[t] += 1
        
        return {
            'total_datasets': len(self.discovered_datasets),
            'by_source_type': by_type,
            'registered_sources': len(self.data_sources),
            'active_sources': sum(1 for s in self.data_sources.values() 
                                if s.get('status') == 'active'),
            'last_scan': max(
                (s.get('last_scan') for s in self.data_sources.values() if s.get('last_scan')),
                default=None
            )
        }


class MetadataEnricher:
    """Enrich discovered datasets with additional metadata."""
    
    @staticmethod
    def calculate_quality_score(dataset: DiscoveredDataset) -> float:
        """Calculate data quality score."""
        score = 0.0
        
        # Has schema
        if dataset.schema:
            score += 20
        
        # Has row count
        if dataset.row_count:
            score += 20
        
        # Has sample data
        if dataset.sample_data:
            score += 30
        
        # Reasonable size
        if dataset.size_bytes and dataset.size_bytes > 0:
            score += 10
        
        # Recent
        if dataset.last_modified:
            days_old = (datetime.now() - dataset.last_modified).days
            if days_old < 30:
                score += 20
            elif days_old < 90:
                score += 10
        
        return min(score, 100)
    
    @staticmethod
    def auto_tag(dataset: DiscoveredDataset) -> List[str]:
        """Auto-generate tags based on content."""
        tags = []
        
        name_lower = dataset.dataset_name.lower()
        
        # Common patterns
        if any(k in name_lower for k in ['sales', 'revenue', 'transaction']):
            tags.append('sales')
        
        if any(k in name_lower for k in ['customer', 'user', 'client']):
            tags.append('customer')
        
        if any(k in name_lower for k in ['product', 'item', 'sku']):
            tags.append('product')
        
        if any(k in name_lower for k in ['order', 'purchase']):
            tags.append('order')
        
        # Date patterns
        for col in dataset.schema.keys():
            col_lower = col.lower()
            if 'date' in col_lower or 'time' in col_lower:
                tags.append('temporal')
            if 'amount' in col_lower or 'price' in col_lower:
                tags.append('financial')
        
        return list(set(tags))
    
    @staticmethod
    def infer_semantic_types(dataset: DiscoveredDataset) -> Dict[str, str]:
        """Infer semantic types for columns."""
        semantic_types = {}
        
        for col, dtype in dataset.schema.items():
            col_lower = col.lower()
            
            # Email
            if 'email' in col_lower:
                semantic_types[col] = 'email'
            
            # Phone
            elif 'phone' in col_lower or 'mobile' in col_lower:
                semantic_types[col] = 'phone'
            
            # Address
            elif 'address' in col_lower or 'street' in col_lower:
                semantic_types[col] = 'address'
            
            # Date
            elif 'date' in col_lower or 'time' in col_lower:
                semantic_types[col] = 'datetime'
            
            # Money
            elif any(k in col_lower for k in ['amount', 'price', 'cost', 'revenue']):
                semantic_types[col] = 'currency'
            
            # Person
            elif any(k in col_lower for k in ['name', 'first', 'last']):
                semantic_types[col] = 'person_name'
            
            # ID
            elif 'id' in col_lower:
                semantic_types[col] = 'identifier'
            
            else:
                semantic_types[col] = 'unknown'
        
        return semantic_types


# Global instance
auto_discovery = AutoDiscoveryEngine()
metadata_enricher = MetadataEnricher()


# Convenience functions
def register_database(name: str, host: str, database: str,
                     username: str, password: str,
                     db_type: str = 'postgresql'):
    """Quick function to register database."""
    auto_discovery.register_data_source(
        source_id=name,
        source_type=DataSourceType.DATABASE,
        connection_params={
            'name': name,
            'type': db_type,
            'host': host,
            'database': database,
            'username': username,
            'password': password
        }
    )


def scan_all() -> Dict[str, List[DiscoveredDataset]]:
    """Quick function to scan all sources."""
    return auto_discovery.scan_all_sources()


def search_catalog(query: str) -> List[DiscoveredDataset]:
    """Quick function to search catalog."""
    return auto_discovery.search_datasets(query)

"""
Big Data Support Module
Provides Dask integration for handling large datasets beyond memory limits
"""
import os
import pandas as pd
import numpy as np
from typing import Union, Optional, List, Dict, Any, Callable
import dask.dataframe as dd
from dask import delayed, compute
from dask.diagnostics import ProgressBar
import dask.array as da
from functools import wraps
import logging

# Configure Dask logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('dde_bigdata')


class BigDataConfig:
    """Configuration for Big Data operations."""
    
    # Chunk sizes for processing
    CHUNK_SIZE = int(os.environ.get("DDE_CHUNK_SIZE", "100000"))  # rows per chunk
    PARTITION_SIZE = os.environ.get("DDE_PARTITION_SIZE", "100MB")
    
    # Memory limits
    MAX_MEMORY_MB = int(os.environ.get("DDE_MAX_MEMORY_MB", "2048"))  # 2GB default
    WORKER_PROCESSES = int(os.environ.get("DDE_WORKER_PROCESSES", "4"))
    
    # Enable/disable big data mode
    ENABLED = os.environ.get("DDE_BIGDATA_ENABLED", "true").lower() == "true"


class LazyOperations:
    """Decorator for lazy computation using Dask."""
    
    @staticmethod
    def lazy(func: Callable) -> Callable:
        """Decorator to convert function to lazy computation."""
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Convert to delayed if big data is enabled
            if BigDataConfig.ENABLED:
                return delayed(func)(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        return wrapper


class BigDataProcessor:
    """Main class for processing large datasets with Dask."""
    
    def __init__(self):
        self.dask_client = None
        self._init_dask()
    
    def _init_dask(self):
        """Initialize Dask client for distributed computing."""
        if not BigDataConfig.ENABLED:
            return
        
        try:
            from dask.distributed import Client
            
            # Create local cluster
            self.dask_client = Client(
                processes=False,
                n_workers=BigDataConfig.WORKER_PROCESSES,
                threads_per_worker=2,
                memory_limit=f"{BigDataConfig.MAX_MEMORY_MB}MB"
            )
            
            logger.info(f"Dask client initialized: {self.dask_client.dashboard_link}")
            
        except Exception as e:
            logger.warning(f"Failed to initialize Dask client: {e}")
            self.dask_client = None
    
    def read_csv_lazy(self, filepath: str, **kwargs) -> dd.DataFrame:
        """
        Read CSV file lazily with Dask.
        
        Args:
            filepath: Path to CSV file
            **kwargs: Additional arguments for dd.read_csv
            
        Returns:
            Dask DataFrame
        """
        blocksize = kwargs.pop('blocksize', BigDataConfig.PARTITION_SIZE)
        
        return dd.read_csv(
            filepath,
            blocksize=blocksize,
            assume_missing=True,
            **kwargs
        )
    
    def read_parquet_lazy(self, filepath: str, **kwargs) -> dd.DataFrame:
        """
        Read Parquet file lazily with Dask.
        
        Args:
            filepath: Path to Parquet file(s)
            **kwargs: Additional arguments for dd.read_parquet
            
        Returns:
            Dask DataFrame
        """
        return dd.read_parquet(filepath, **kwargs)
    
    def read_excel_lazy(self, filepath: str, sheet_name: str = 0,
                       chunksize: int = 10000) -> dd.DataFrame:
        """
        Read Excel file lazily by converting to chunks.
        
        Args:
            filepath: Path to Excel file
            sheet_name: Sheet to read
            chunksize: Rows per chunk
            
        Returns:
            Dask DataFrame
        """
        # Read Excel in chunks
        @delayed
        def read_chunk(skip_rows, nrows):
            return pd.read_excel(
                filepath,
                sheet_name=sheet_name,
                skiprows=skip_rows,
                nrows=nrows
            )
        
        # Get total rows first
        total_rows = len(pd.read_excel(filepath, sheet_name=sheet_name, nrows=0))
        
        # Create delayed tasks for each chunk
        delayed_dfs = []
        for i in range(0, total_rows, chunksize):
            delayed_dfs.append(read_chunk(i, chunksize))
        
        return dd.from_delayed(delayed_dfs)
    
    def should_use_dask(self, df_or_path: Union[pd.DataFrame, str, dd.DataFrame]) -> bool:
        """
        Determine if Dask should be used based on data size.
        
        Args:
            df_or_path: DataFrame or file path
            
        Returns:
            True if Dask processing is recommended
        """
        if not BigDataConfig.ENABLED:
            return False
        
        if isinstance(df_or_path, dd.DataFrame):
            return True
        
        if isinstance(df_or_path, pd.DataFrame):
            # Estimate memory usage
            memory_mb = df_or_path.memory_usage(deep=True).sum() / (1024 * 1024)
            return memory_mb > (BigDataConfig.MAX_MEMORY_MB * 0.5)
        
        if isinstance(df_or_path, str):
            # Check file size
            file_size_mb = os.path.getsize(df_or_path) / (1024 * 1024)
            return file_size_mb > (BigDataConfig.MAX_MEMORY_MB * 0.5)
        
        return False
    
    def to_dask(self, df: pd.DataFrame, npartitions: Optional[int] = None) -> dd.DataFrame:
        """
        Convert Pandas DataFrame to Dask DataFrame.
        
        Args:
            df: Pandas DataFrame
            npartitions: Number of partitions (auto if None)
            
        Returns:
            Dask DataFrame
        """
        if npartitions is None:
            # Calculate optimal partitions
            total_rows = len(df)
            npartitions = max(1, total_rows // BigDataConfig.CHUNK_SIZE)
        
        return dd.from_pandas(df, npartitions=npartitions)
    
    def to_pandas(self, ddf: dd.DataFrame, compute_now: bool = True) -> pd.DataFrame:
        """
        Convert Dask DataFrame to Pandas DataFrame.
        
        Args:
            ddf: Dask DataFrame
            compute_now: Whether to compute immediately
            
        Returns:
            Pandas DataFrame
        """
        if compute_now:
            with ProgressBar():
                return ddf.compute()
        return ddf
    
    def process_large_file(self, filepath: str, 
                          processor_func: Callable,
                          output_path: Optional[str] = None) -> Any:
        """
        Process a large file in chunks using a custom function.
        
        Args:
            filepath: Input file path
            processor_func: Function to apply to each chunk
            output_path: Optional output path
            
        Returns:
            Processing results
        """
        # Read lazily
        ddf = self.read_csv_lazy(filepath)
        
        # Apply processing
        result = processor_func(ddf)
        
        # Save if output path provided
        if output_path:
            if output_path.endswith('.csv'):
                result.to_csv(output_path, index=False, single_file=True)
            elif output_path.endswith('.parquet'):
                result.to_parquet(output_path)
        
        return result
    
    def parallel_apply(self, ddf: dd.DataFrame, 
                      func: Callable,
                      axis: int = 0,
                      meta: Optional[Any] = None) -> dd.DataFrame:
        """
        Apply function in parallel to Dask DataFrame.
        
        Args:
            ddf: Dask DataFrame
            func: Function to apply
            axis: Axis to apply along
            meta: Metadata for result
            
        Returns:
            Transformed Dask DataFrame
        """
        if meta is None:
            # Infer metadata from first partition
            meta = ddf._meta.apply(func, axis=axis)
        
        return ddf.apply(func, axis=axis, meta=meta)
    
    def groupby_agg(self, ddf: dd.DataFrame, 
                   group_cols: List[str],
                   agg_dict: Dict[str, str]) -> dd.DataFrame:
        """
        Perform groupby aggregation on large dataset.
        
        Args:
            ddf: Dask DataFrame
            group_cols: Columns to group by
            agg_dict: Aggregation dictionary {column: operation}
            
        Returns:
            Aggregated Dask DataFrame
        """
        return ddf.groupby(group_cols).agg(agg_dict)
    
    def merge_large(self, left: dd.DataFrame, 
                   right: dd.DataFrame,
                   on: Union[str, List[str]],
                   how: str = 'inner') -> dd.DataFrame:
        """
        Merge two large DataFrames efficiently.
        
        Args:
            left: Left Dask DataFrame
            right: Right Dask DataFrame
            on: Merge key(s)
            how: Merge type
            
        Returns:
            Merged Dask DataFrame
        """
        return left.merge(right, on=on, how=how)
    
    def parallel_sort(self, ddf: dd.DataFrame, 
                     by: Union[str, List[str]],
                     ascending: bool = True) -> dd.DataFrame:
        """
        Sort large DataFrame in parallel.
        
        Args:
            ddf: Dask DataFrame
            by: Column(s) to sort by
            ascending: Sort order
            
        Returns:
            Sorted Dask DataFrame
        """
        return ddf.set_index(by, sorted=ascending)
    
    def compute_statistics(self, ddf: dd.DataFrame) -> Dict[str, Any]:
        """
        Compute summary statistics for large DataFrame.
        
        Args:
            ddf: Dask DataFrame
            
        Returns:
            Statistics dictionary
        """
        with ProgressBar():
            # Basic stats
            stats = {
                'rows': ddf.shape[0].compute(),
                'columns': len(ddf.columns),
                'memory_usage_mb': None,  # Would need custom computation
                'partitions': ddf.npartitions
            }
            
            # Numeric columns stats
            numeric_cols = ddf.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                stats['numeric_summary'] = ddf[numeric_cols].describe().compute().to_dict()
            
            # Categorical columns
            cat_cols = ddf.select_dtypes(include=['object']).columns.tolist()
            stats['categorical_columns'] = cat_cols
            
            return stats
    
    def out_of_core_processing(self, input_path: str,
                               process_func: Callable,
                               output_path: str,
                               batch_size: int = 100000):
        """
        Process data larger than memory in batches.
        
        Args:
            input_path: Input file path
            process_func: Function to process each batch
            output_path: Output file path
            batch_size: Rows per batch
        """
        # Read in chunks
        reader = pd.read_csv(input_path, chunksize=batch_size)
        
        first_chunk = True
        for chunk in reader:
            # Process chunk
            processed = process_func(chunk)
            
            # Write to output
            if first_chunk:
                processed.to_csv(output_path, index=False, mode='w')
                first_chunk = False
            else:
                processed.to_csv(output_path, index=False, mode='a', header=False)
        
        logger.info(f"Out-of-core processing complete: {output_path}")
    
    def optimize_partitions(self, ddf: dd.DataFrame, 
                           target_size: str = "100MB") -> dd.DataFrame:
        """
        Repartition DataFrame for optimal performance.
        
        Args:
            ddf: Dask DataFrame
            target_size: Target partition size
            
        Returns:
            Optimized Dask DataFrame
        """
        return ddf.repartition(partition_size=target_size)
    
    def persist_to_memory(self, ddf: dd.DataFrame) -> dd.DataFrame:
        """
        Persist DataFrame to distributed memory for repeated computations.
        
        Args:
            ddf: Dask DataFrame
            
        Returns:
            Persisted Dask DataFrame
        """
        if self.dask_client:
            return ddf.persist()
        return ddf
    
    def get_dashboard_link(self) -> Optional[str]:
        """Get Dask dashboard URL for monitoring."""
        if self.dask_client:
            return self.dask_client.dashboard_link
        return None
    
    def close(self):
        """Close Dask client and release resources."""
        if self.dask_client:
            self.dask_client.close()
            self.dask_client = None


class DistributedML:
    """Distributed machine learning using Dask-ML."""
    
    @staticmethod
    def parallel_preprocessing(ddf: dd.DataFrame,
                              scaler_type: str = 'standard') -> dd.DataFrame:
        """
        Apply preprocessing in parallel.
        
        Args:
            ddf: Dask DataFrame
            scaler_type: 'standard' or 'minmax'
            
        Returns:
            Scaled Dask DataFrame
        """
        try:
            from dask_ml.preprocessing import StandardScaler, MinMaxScaler
            
            numeric_cols = ddf.select_dtypes(include=[np.number]).columns
            
            if scaler_type == 'standard':
                scaler = StandardScaler()
            else:
                scaler = MinMaxScaler()
            
            # Fit and transform
            scaler.fit(ddf[numeric_cols])
            scaled = scaler.transform(ddf[numeric_cols])
            
            # Replace columns
            for i, col in enumerate(numeric_cols):
                ddf[col] = scaled[:, i]
            
            return ddf
            
        except ImportError:
            logger.warning("dask-ml not installed. Using pandas preprocessing.")
            return ddf
    
    @staticmethod
    def parallel_cv(X: da.Array, y: da.Array,
                    model, cv: int = 5) -> Dict[str, Any]:
        """
        Perform parallel cross-validation.
        
        Args:
            X: Feature array
            y: Target array
            model: Scikit-learn model
            cv: Number of folds
            
        Returns:
            Cross-validation results
        """
        try:
            from dask_ml.model_selection import cross_val_score
            
            scores = cross_val_score(model, X, y, cv=cv)
            
            return {
                'scores': scores.compute(),
                'mean': scores.mean().compute(),
                'std': scores.std().compute()
            }
            
        except ImportError:
            logger.warning("dask-ml not installed.")
            return {}


class DataPartitioner:
    """Handle data partitioning strategies."""
    
    @staticmethod
    def partition_by_column(ddf: dd.DataFrame, 
                           column: str,
                           output_dir: str):
        """
        Partition data by column value and save to separate files.
        
        Args:
            ddf: Dask DataFrame
            column: Column to partition by
            output_dir: Output directory
        """
        # Get unique values
        unique_values = ddf[column].unique().compute()
        
        for value in unique_values:
            # Filter and save
            partition = ddf[ddf[column] == value]
            output_path = f"{output_dir}/partition_{value}.csv"
            partition.to_csv(output_path, index=False, single_file=True)
        
        logger.info(f"Partitioned by {column} into {len(unique_values)} files")
    
    @staticmethod
    def time_partition(ddf: dd.DataFrame,
                      date_column: str,
                      frequency: str = 'M',
                      output_dir: str = None) -> Dict[str, dd.DataFrame]:
        """
        Partition data by time periods.
        
        Args:
            ddf: Dask DataFrame
            date_column: Date column name
            frequency: 'D' daily, 'W' weekly, 'M' monthly, 'Y' yearly
            output_dir: Optional output directory
            
        Returns:
            Dictionary of {period: DataFrame}
        """
        # Convert to datetime if needed
        if ddf[date_column].dtype != 'datetime64[ns]':
            ddf[date_column] = dd.to_datetime(ddf[date_column])
        
        # Extract period
        if frequency == 'D':
            ddf['_period'] = ddf[date_column].dt.date
        elif frequency == 'W':
            ddf['_period'] = ddf[date_column].dt.to_period('W').astype(str)
        elif frequency == 'M':
            ddf['_period'] = ddf[date_column].dt.to_period('M').astype(str)
        elif frequency == 'Y':
            ddf['_period'] = ddf[date_column].dt.year
        
        partitions = {}
        unique_periods = ddf['_period'].unique().compute()
        
        for period in unique_periods:
            partition = ddf[ddf['_period'] == period].drop(columns=['_period'])
            partitions[str(period)] = partition
            
            if output_dir:
                output_path = f"{output_dir}/{period}.parquet"
                partition.to_parquet(output_path)
        
        return partitions


# Global instance
bigdata_processor = BigDataProcessor()


def auto_scale_processing(df: Union[pd.DataFrame, dd.DataFrame]) -> Union[pd.DataFrame, dd.DataFrame]:
    """
    Automatically scale processing based on data size.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Pandas or Dask DataFrame based on size
    """
    if bigdata_processor.should_use_dask(df):
        if isinstance(df, pd.DataFrame):
            logger.info("Converting to Dask DataFrame for large dataset")
            return bigdata_processor.to_dask(df)
    
    return df

"""
Dataset Version Control Module
Provides Git-style versioning for datasets with branching and rollback
"""
import pandas as pd
import hashlib
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import shutil


class VersionStatus(Enum):
    """Version status."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    MERGED = "merged"


@dataclass
class DatasetVersion:
    """Dataset version information."""
    version_id: str
    commit_hash: str
    parent_version: Optional[str]
    branch: str
    author: str
    message: str
    timestamp: datetime
    row_count: int
    column_count: int
    schema_hash: str
    data_hash: str
    tags: List[str] = field(default_factory=list)
    status: VersionStatus = VersionStatus.ACTIVE


@dataclass
class Branch:
    """Branch information."""
    name: str
    head_version: str
    created_at: datetime
    author: str
    is_default: bool = False


class DatasetVersionControl:
    """Git-style version control for datasets."""
    
    def __init__(self, dataset_name: str, storage_path: str = "version_control"):
        self.dataset_name = dataset_name
        self.storage_path = Path(storage_path) / dataset_name
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.versions: Dict[str, DatasetVersion] = {}
        self.branches: Dict[str, Branch] = {}
        self.current_branch: str = "main"
        self.tags: Dict[str, str] = {}  # tag -> version_id
        
        # Initialize default branch
        self._init_default_branch()
    
    def _init_default_branch(self):
        """Initialize default main branch."""
        if "main" not in self.branches:
            self.branches["main"] = Branch(
                name="main",
                head_version=None,
                created_at=datetime.now(),
                author="system",
                is_default=True
            )
    
    def commit(self, df: pd.DataFrame, message: str,
              author: str, tags: List[str] = None) -> DatasetVersion:
        """
        Commit a new version of the dataset.
        
        Args:
            df: DataFrame to commit
            message: Commit message
            author: Author name
            tags: Optional tags
            
        Returns:
            DatasetVersion info
        """
        # Generate version ID
        timestamp = datetime.now()
        version_id = f"v_{timestamp.strftime('%Y%m%d_%H%M%S')}"
        
        # Calculate hashes
        schema_hash = self._calculate_schema_hash(df)
        data_hash = self._calculate_data_hash(df)
        commit_hash = hashlib.sha256(
            f"{schema_hash}{data_hash}{message}{timestamp}".encode()
        ).hexdigest()[:12]
        
        # Get parent version
        parent_version = self.branches[self.current_branch].head_version
        
        # Create version
        version = DatasetVersion(
            version_id=version_id,
            commit_hash=commit_hash,
            parent_version=parent_version,
            branch=self.current_branch,
            author=author,
            message=message,
            timestamp=timestamp,
            row_count=len(df),
            column_count=len(df.columns),
            schema_hash=schema_hash,
            data_hash=data_hash,
            tags=tags or []
        )
        
        # Save data
        self._save_version_data(version_id, df)
        
        # Update metadata
        self.versions[version_id] = version
        self.branches[self.current_branch].head_version = version_id
        
        # Save tags
        if tags:
            for tag in tags:
                self.tags[tag] = version_id
        
        return version
    
    def _calculate_schema_hash(self, df: pd.DataFrame) -> str:
        """Calculate hash of DataFrame schema."""
        schema_str = json.dumps({
            col: str(df[col].dtype) for col in df.columns
        }, sort_keys=True)
        return hashlib.sha256(schema_str.encode()).hexdigest()[:16]
    
    def _calculate_data_hash(self, df: pd.DataFrame) -> str:
        """Calculate hash of DataFrame content."""
        # Use first 1000 rows for performance
        sample = df.head(1000).to_json()
        return hashlib.sha256(sample.encode()).hexdigest()[:16]
    
    def _save_version_data(self, version_id: str, df: pd.DataFrame):
        """Save version data to storage."""
        version_path = self.storage_path / f"{version_id}.parquet"
        df.to_parquet(version_path, index=False)
    
    def checkout(self, version_id: str) -> pd.DataFrame:
        """Checkout a specific version."""
        if version_id not in self.versions:
            raise ValueError(f"Version {version_id} not found")
        
        version_path = self.storage_path / f"{version_id}.parquet"
        
        if not version_path.exists():
            raise FileNotFoundError(f"Version data not found: {version_id}")
        
        return pd.read_parquet(version_path)
    
    def get_version_history(self, branch: str = None) -> List[DatasetVersion]:
        """Get version history for branch."""
        branch = branch or self.current_branch
        
        history = []
        current = self.branches[branch].head_version
        
        while current:
            version = self.versions.get(current)
            if version:
                history.append(version)
                current = version.parent_version
            else:
                break
        
        return history
    
    def create_branch(self, branch_name: str, 
                     from_version: str = None,
                     author: str = "user") -> Branch:
        """Create new branch from version."""
        if branch_name in self.branches:
            raise ValueError(f"Branch {branch_name} already exists")
        
        # Get starting version
        if from_version:
            if from_version not in self.versions:
                raise ValueError(f"Version {from_version} not found")
            head_version = from_version
        else:
            head_version = self.branches[self.current_branch].head_version
        
        branch = Branch(
            name=branch_name,
            head_version=head_version,
            created_at=datetime.now(),
            author=author
        )
        
        self.branches[branch_name] = branch
        return branch
    
    def switch_branch(self, branch_name: str):
        """Switch to different branch."""
        if branch_name not in self.branches:
            raise ValueError(f"Branch {branch_name} not found")
        
        self.current_branch = branch_name
    
    def merge_branch(self, source_branch: str,
                    target_branch: str = None,
                    author: str = "user") -> DatasetVersion:
        """Merge source branch into target branch."""
        target = target_branch or self.current_branch
        
        if source_branch not in self.branches:
            raise ValueError(f"Source branch {source_branch} not found")
        if target not in self.branches:
            raise ValueError(f"Target branch {target} not found")
        
        # Get latest versions
        source_version = self.branches[source_branch].head_version
        target_version = self.branches[target].head_version
        
        if not source_version:
            raise ValueError(f"Source branch {source_branch} has no commits")
        
        # Load data
        source_df = self.checkout(source_version) if source_version else pd.DataFrame()
        target_df = self.checkout(target_version) if target_version else pd.DataFrame()
        
        # Simple merge (union of rows)
        # In production, would have more sophisticated merge logic
        merged_df = pd.concat([target_df, source_df], ignore_index=True)
        merged_df = merged_df.drop_duplicates()
        
        # Commit merge
        version = self.commit(
            merged_df,
            f"Merge branch '{source_branch}' into {target}",
            author,
            tags=["merge"]
        )
        
        # Mark source as merged
        for v in self.versions.values():
            if v.branch == source_branch:
                v.status = VersionStatus.MERGED
        
        return version
    
    def rollback(self, steps: int = 1) -> pd.DataFrame:
        """Rollback to previous version."""
        history = self.get_version_history()
        
        if len(history) <= steps:
            raise ValueError("Cannot rollback that far")
        
        target_version = history[steps].version_id
        return self.checkout(target_version)
    
    def compare_versions(self, version1: str, 
                        version2: str) -> Dict[str, Any]:
        """Compare two versions."""
        v1 = self.versions.get(version1)
        v2 = self.versions.get(version2)
        
        if not v1 or not v2:
            raise ValueError("Version not found")
        
        df1 = self.checkout(version1)
        df2 = self.checkout(version2)
        
        return {
            'version1': {
                'id': version1,
                'author': v1.author,
                'timestamp': v1.timestamp,
                'rows': v1.row_count,
                'columns': v1.column_count
            },
            'version2': {
                'id': version2,
                'author': v2.author,
                'timestamp': v2.timestamp,
                'rows': v2.row_count,
                'columns': v2.column_count
            },
            'row_diff': v2.row_count - v1.row_count,
            'column_diff': v2.column_count - v1.column_count,
            'schema_changed': v1.schema_hash != v2.schema_hash,
            'data_changed': v1.data_hash != v2.data_hash
        }
    
    def tag_version(self, version_id: str, tag: str):
        """Tag a version."""
        if version_id not in self.versions:
            raise ValueError(f"Version {version_id} not found")
        
        self.tags[tag] = version_id
        self.versions[version_id].tags.append(tag)
    
    def get_tagged_version(self, tag: str) -> Optional[pd.DataFrame]:
        """Get version by tag."""
        version_id = self.tags.get(tag)
        if version_id:
            return self.checkout(version_id)
        return None
    
    def get_status(self) -> Dict[str, Any]:
        """Get version control status."""
        return {
            'dataset': self.dataset_name,
            'current_branch': self.current_branch,
            'branches': list(self.branches.keys()),
            'total_versions': len(self.versions),
            'current_version': self.branches[self.current_branch].head_version,
            'tags': list(self.tags.keys())
        }


class VersionManager:
    """Manage multiple dataset version controls."""
    
    def __init__(self, base_path: str = "version_control"):
        self.base_path = Path(base_path)
        self.repositories: Dict[str, DatasetVersionControl] = {}
    
    def get_or_create_repo(self, dataset_name: str) -> DatasetVersionControl:
        """Get or create version control for dataset."""
        if dataset_name not in self.repositories:
            self.repositories[dataset_name] = DatasetVersionControl(
                dataset_name, str(self.base_path)
            )
        return self.repositories[dataset_name]
    
    def list_repositories(self) -> List[str]:
        """List all version-controlled datasets."""
        return list(self.repositories.keys())


# Global instance
version_manager = VersionManager()


# Convenience functions
def commit_dataset(df: pd.DataFrame, dataset_name: str,
                   message: str, author: str = "user") -> DatasetVersion:
    """Quick function to commit dataset."""
    repo = version_manager.get_or_create_repo(dataset_name)
    return repo.commit(df, message, author)


def get_dataset_history(dataset_name: str) -> List[DatasetVersion]:
    """Quick function to get dataset history."""
    repo = version_manager.get_or_create_repo(dataset_name)
    return repo.get_version_history()


def checkout_dataset_version(dataset_name: str, 
                            version_id: str) -> pd.DataFrame:
    """Quick function to checkout version."""
    repo = version_manager.get_or_create_repo(dataset_name)
    return repo.checkout(version_id)

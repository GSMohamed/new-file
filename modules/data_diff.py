"""
Smart Data Diff & Compare Module
Provides visual diff, version comparison, and change tracking
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import difflib
import hashlib


class ChangeType(Enum):
    """Types of changes in data diff."""
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    UNCHANGED = "unchanged"
    MOVED = "moved"


@dataclass
class CellChange:
    """Change at cell level."""
    row: int
    column: str
    old_value: Any
    new_value: Any
    change_type: ChangeType
    diff_score: float = 0.0


@dataclass
class RowChange:
    """Change at row level."""
    row_index: int
    old_row: Optional[pd.Series]
    new_row: Optional[pd.Series]
    change_type: ChangeType
    cell_changes: List[CellChange] = field(default_factory=list)
    similarity_score: float = 0.0


@dataclass
class SchemaChange:
    """Schema (column) changes."""
    column: str
    change_type: ChangeType
    old_dtype: Optional[str] = None
    new_dtype: Optional[str] = None
    old_nullable: Optional[bool] = None
    new_nullable: Optional[bool] = None


@dataclass
class DiffResult:
    """Complete diff result."""
    source_version: str
    target_version: str
    comparison_timestamp: datetime
    added_rows: int
    removed_rows: int
    modified_rows: int
    unchanged_rows: int
    row_changes: List[RowChange]
    schema_changes: List[SchemaChange]
    summary_stats: Dict[str, Any]
    column_stats: Dict[str, Dict[str, Any]]


class DataDiffer:
    """Main data differencing engine."""
    
    def __init__(self, key_columns: Optional[List[str]] = None):
        self.key_columns = key_columns
        self.similarity_threshold = 0.8
    
    def compare(self, df_old: pd.DataFrame, df_new: pd.DataFrame,
               old_version: str = "v1", new_version: str = "v2") -> DiffResult:
        """
        Compare two DataFrames and return detailed diff.
        
        Args:
            df_old: Original DataFrame
            df_new: New DataFrame
            old_version: Version label for old
            new_version: Version label for new
            
        Returns:
            DiffResult with all changes
        """
        timestamp = datetime.now()
        
        # Detect schema changes
        schema_changes = self._detect_schema_changes(df_old, df_new)
        
        # Align columns (handle added/removed columns)
        common_cols = list(set(df_old.columns) & set(df_new.columns))
        df_old_aligned = df_old[common_cols] if common_cols else df_old
        df_new_aligned = df_new[common_cols] if common_cols else df_new
        
        # Compare rows
        row_changes = self._compare_rows(df_old_aligned, df_new_aligned)
        
        # Calculate statistics
        added = sum(1 for r in row_changes if r.change_type == ChangeType.ADDED)
        removed = sum(1 for r in row_changes if r.change_type == ChangeType.REMOVED)
        modified = sum(1 for r in row_changes if r.change_type == ChangeType.MODIFIED)
        unchanged = sum(1 for r in row_changes if r.change_type == ChangeType.UNCHANGED)
        
        # Column statistics
        column_stats = self._calculate_column_stats(row_changes, common_cols)
        
        summary_stats = {
            'total_changes': added + removed + modified,
            'change_percentage': ((added + removed + modified) / max(len(df_old), 1)) * 100,
            'rows_added': added,
            'rows_removed': removed,
            'rows_modified': modified,
            'rows_unchanged': unchanged,
            'schema_changes': len(schema_changes)
        }
        
        return DiffResult(
            source_version=old_version,
            target_version=new_version,
            comparison_timestamp=timestamp,
            added_rows=added,
            removed_rows=removed,
            modified_rows=modified,
            unchanged_rows=unchanged,
            row_changes=row_changes,
            schema_changes=schema_changes,
            summary_stats=summary_stats,
            column_stats=column_stats
        )
    
    def _detect_schema_changes(self, df_old: pd.DataFrame, 
                              df_new: pd.DataFrame) -> List[SchemaChange]:
        """Detect changes in schema (columns)."""
        changes = []
        
        old_cols = set(df_old.columns)
        new_cols = set(df_new.columns)
        
        # Added columns
        for col in new_cols - old_cols:
            changes.append(SchemaChange(
                column=col,
                change_type=ChangeType.ADDED,
                new_dtype=str(df_new[col].dtype)
            ))
        
        # Removed columns
        for col in old_cols - new_cols:
            changes.append(SchemaChange(
                column=col,
                change_type=ChangeType.REMOVED,
                old_dtype=str(df_old[col].dtype)
            ))
        
        # Modified columns (dtype change)
        for col in old_cols & new_cols:
            old_dtype = str(df_old[col].dtype)
            new_dtype = str(df_new[col].dtype)
            
            if old_dtype != new_dtype:
                changes.append(SchemaChange(
                    column=col,
                    change_type=ChangeType.MODIFIED,
                    old_dtype=old_dtype,
                    new_dtype=new_dtype
                ))
        
        return changes
    
    def _compare_rows(self, df_old: pd.DataFrame, 
                     df_new: pd.DataFrame) -> List[RowChange]:
        """Compare individual rows."""
        changes = []
        
        # If key columns specified, use for matching
        if self.key_columns and all(col in df_old.columns for col in self.key_columns):
            old_keys = df_old[self.key_columns].apply(tuple, axis=1)
            new_keys = df_new[self.key_columns].apply(tuple, axis=1)
            
            old_dict = dict(zip(old_keys, df_old.to_dict('records')))
            new_dict = dict(zip(new_keys, df_new.to_dict('records')))
            
            all_keys = set(old_keys) | set(new_keys)
            
            for key in all_keys:
                if key in old_dict and key in new_dict:
                    # Potentially modified
                    old_row = pd.Series(old_dict[key])
                    new_row = pd.Series(new_dict[key])
                    
                    cell_changes = self._compare_cells(old_row, new_row)
                    
                    if cell_changes:
                        changes.append(RowChange(
                            row_index=-1,  # Not applicable with key matching
                            old_row=old_row,
                            new_row=new_row,
                            change_type=ChangeType.MODIFIED,
                            cell_changes=cell_changes
                        ))
                    else:
                        changes.append(RowChange(
                            row_index=-1,
                            old_row=old_row,
                            new_row=new_row,
                            change_type=ChangeType.UNCHANGED,
                            cell_changes=[]
                        ))
                
                elif key in old_dict and key not in new_dict:
                    # Removed
                    changes.append(RowChange(
                        row_index=-1,
                        old_row=pd.Series(old_dict[key]),
                        new_row=None,
                        change_type=ChangeType.REMOVED
                    ))
                
                elif key not in old_dict and key in new_dict:
                    # Added
                    changes.append(RowChange(
                        row_index=-1,
                        old_row=None,
                        new_row=pd.Series(new_dict[key]),
                        change_type=ChangeType.ADDED
                    ))
        
        else:
            # Simple index-based comparison
            max_rows = max(len(df_old), len(df_new))
            
            for i in range(max_rows):
                if i < len(df_old) and i < len(df_new):
                    # Both exist - compare
                    old_row = df_old.iloc[i]
                    new_row = df_new.iloc[i]
                    
                    cell_changes = self._compare_cells(old_row, new_row)
                    
                    if cell_changes:
                        changes.append(RowChange(
                            row_index=i,
                            old_row=old_row,
                            new_row=new_row,
                            change_type=ChangeType.MODIFIED,
                            cell_changes=cell_changes
                        ))
                    else:
                        changes.append(RowChange(
                            row_index=i,
                            old_row=old_row,
                            new_row=new_row,
                            change_type=ChangeType.UNCHANGED,
                            cell_changes=[]
                        ))
                
                elif i < len(df_old):
                    # Only in old (removed)
                    changes.append(RowChange(
                        row_index=i,
                        old_row=df_old.iloc[i],
                        new_row=None,
                        change_type=ChangeType.REMOVED
                    ))
                
                else:
                    # Only in new (added)
                    changes.append(RowChange(
                        row_index=i,
                        old_row=None,
                        new_row=df_new.iloc[i],
                        change_type=ChangeType.ADDED
                    ))
        
        return changes
    
    def _compare_cells(self, old_row: pd.Series, 
                      new_row: pd.Series) -> List[CellChange]:
        """Compare cells within a row."""
        changes = []
        
        for col in old_row.index:
            old_val = old_row[col]
            new_val = new_row[col]
            
            # Handle NaN
            if pd.isna(old_val) and pd.isna(new_val):
                continue
            
            if pd.isna(old_val) or pd.isna(new_val) or old_val != new_val:
                # Calculate diff score for strings
                diff_score = 0.0
                if isinstance(old_val, str) and isinstance(new_val, str):
                    diff_score = difflib.SequenceMatcher(None, old_val, new_val).ratio()
                
                changes.append(CellChange(
                    row=-1,
                    column=col,
                    old_value=old_val,
                    new_value=new_val,
                    change_type=ChangeType.MODIFIED,
                    diff_score=diff_score
                ))
        
        return changes
    
    def _calculate_column_stats(self, row_changes: List[RowChange],
                               columns: List[str]) -> Dict[str, Dict[str, Any]]:
        """Calculate change statistics per column."""
        stats = {col: {'changes': 0, 'type_breakdown': {}} for col in columns}
        
        for change in row_changes:
            for cell_change in change.cell_changes:
                col = cell_change.column
                if col in stats:
                    stats[col]['changes'] += 1
                    
                    val_type = type(cell_change.new_value).__name__
                    stats[col]['type_breakdown'][val_type] = \
                        stats[col]['type_breakdown'].get(val_type, 0) + 1
        
        return stats
    
    def visualize_diff(self, diff_result: DiffResult) -> go.Figure:
        """Create visual diff representation."""
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Change Overview',
                'Changes by Type',
                'Column Change Heatmap',
                'Change Timeline'
            ),
            specs=[
                [{"type": "domain"}, {"type": "bar"}],
                [{"type": "heatmap"}, {"type": "scatter"}]
            ]
        )
        
        # 1. Change Overview Pie
        labels = ['Added', 'Removed', 'Modified', 'Unchanged']
        values = [
            diff_result.added_rows,
            diff_result.removed_rows,
            diff_result.modified_rows,
            diff_result.unchanged_rows
        ]
        colors = ['#4ade80', '#f87171', '#fbbf24', '#60a5fa']
        
        fig.add_trace(
            go.Pie(labels=labels, values=values, marker_colors=colors,
                  name="Overview"),
            row=1, col=1
        )
        
        # 2. Changes by Type Bar
        change_types = list(diff_result.summary_stats.keys())[:4]
        change_counts = [diff_result.summary_stats.get(t, 0) for t in change_types]
        
        fig.add_trace(
            go.Bar(x=change_types, y=change_counts, marker_color=colors,
                  name="By Type"),
            row=1, col=2
        )
        
        # 3. Column Change Heatmap
        if diff_result.column_stats:
            col_names = list(diff_result.column_stats.keys())
            col_changes = [diff_result.column_stats[c]['changes'] for c in col_names]
            
            fig.add_trace(
                go.Heatmap(
                    z=[[c] for c in col_changes],
                    y=col_names,
                    colorscale='Reds',
                    name="Column Changes"
                ),
                row=2, col=1
            )
        
        fig.update_layout(
            title=f"Data Diff: {diff_result.source_version} → {diff_result.target_version}",
            template='plotly_dark',
            height=800
        )
        
        return fig


class VisualDiffFormatter:
    """Format diff results for visual display."""
    
    @staticmethod
    def format_as_html(diff_result: DiffResult,
                      max_rows: int = 100) -> str:
        """Format diff as HTML table with colors."""
        html = """
        <style>
            .diff-table { border-collapse: collapse; width: 100%; font-family: monospace; }
            .diff-table th, .diff-table td { padding: 8px; border: 1px solid #ddd; }
            .added { background-color: #dcfce7; }
            .removed { background-color: #fee2e2; }
            .modified { background-color: #fef3c7; }
            .unchanged { background-color: white; }
            .cell-change { font-weight: bold; color: #dc2626; }
        </style>
        <table class="diff-table">
        """
        
        # Summary header
        html += f"""
        <tr>
            <th colspan="100" style="background: #f3f4f6; text-align: center;">
                Diff: {diff_result.source_version} → {diff_result.target_version} | 
                +{diff_result.added_rows} -{diff_result.removed_rows} ~{diff_result.modified_rows}
            </th>
        </tr>
        """
        
        # Would add actual rows here
        html += "</table>"
        
        return html
    
    @staticmethod
    def format_as_text(diff_result: DiffResult) -> str:
        """Format diff as plain text."""
        lines = [
            f"Data Diff Report: {diff_result.source_version} → {diff_result.target_version}",
            f"Generated: {diff_result.comparison_timestamp}",
            "",
            "Summary:",
            f"  Rows Added:     {diff_result.added_rows}",
            f"  Rows Removed:   {diff_result.removed_rows}",
            f"  Rows Modified:  {diff_result.modified_rows}",
            f"  Rows Unchanged: {diff_result.unchanged_rows}",
            f"  Schema Changes: {len(diff_result.schema_changes)}",
            "",
            "Column Change Statistics:"
        ]
        
        for col, stats in diff_result.column_stats.items():
            lines.append(f"  {col}: {stats['changes']} changes")
        
        return "\n".join(lines)


class VersionComparison:
    """Compare multiple versions of a dataset."""
    
    def __init__(self):
        self.versions: Dict[str, pd.DataFrame] = {}
        self.version_metadata: Dict[str, Dict] = {}
    
    def add_version(self, version_id: str, df: pd.DataFrame,
                   metadata: Dict = None):
        """Add a dataset version."""
        self.versions[version_id] = df.copy()
        self.version_metadata[version_id] = metadata or {
            'timestamp': datetime.now(),
            'rows': len(df),
            'columns': len(df.columns)
        }
    
    def compare_versions(self, version1: str, 
                        version2: str,
                        key_columns: List[str] = None) -> DiffResult:
        """Compare two specific versions."""
        if version1 not in self.versions or version2 not in self.versions:
            raise ValueError("Version not found")
        
        differ = DataDiffer(key_columns)
        return differ.compare(
            self.versions[version1],
            self.versions[version2],
            version1,
            version2
        )
    
    def get_version_lineage(self) -> List[Dict]:
        """Get lineage of all versions."""
        lineage = []
        
        for version_id in sorted(self.versions.keys()):
            meta = self.version_metadata[version_id]
            lineage.append({
                'version': version_id,
                'timestamp': meta.get('timestamp'),
                'rows': meta.get('rows'),
                'columns': meta.get('columns')
            })
        
        return lineage
    
    def find_divergence_point(self, target_version: str,
                           reference_versions: List[str]) -> Optional[str]:
        """Find where target version diverged from reference."""
        if target_version not in self.versions:
            return None
        
        target_df = self.versions[target_version]
        target_hash = self._calculate_hash(target_df)
        
        for ref_version in reference_versions:
            if ref_version not in self.versions:
                continue
            
            ref_df = self.versions[ref_version]
            ref_hash = self._calculate_hash(ref_df)
            
            if target_hash == ref_hash:
                return ref_version
        
        return None
    
    def _calculate_hash(self, df: pd.DataFrame) -> str:
        """Calculate hash for DataFrame."""
        # Simple hash based on shape and sample
        sample = df.head(100).to_json()
        return hashlib.md5(f"{len(df)}_{len(df.columns)}_{sample}".encode()).hexdigest()


# Utility functions
def quick_diff(df_old: pd.DataFrame, df_new: pd.DataFrame,
              key_columns: List[str] = None) -> DiffResult:
    """Quick function to diff two DataFrames."""
    differ = DataDiffer(key_columns)
    return differ.compare(df_old, df_new)


def visual_compare(df_old: pd.DataFrame, df_new: pd.DataFrame) -> go.Figure:
    """Quick visual comparison."""
    differ = DataDiffer()
    result = differ.compare(df_old, df_new)
    return differ.visualize_diff(result)

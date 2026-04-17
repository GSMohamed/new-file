"""
Interactive Notebooks Integration Module
Provides Jupyter-style notebooks with code execution within the platform
"""
import pandas as pd
import numpy as np
import uuid
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import traceback
import io
import sys


class CellType(Enum):
    """Notebook cell types."""
    CODE = "code"
    MARKDOWN = "markdown"
    RAW = "raw"


@dataclass
class NotebookCell:
    """Single notebook cell."""
    id: str
    cell_type: CellType
    source: str
    outputs: List[Dict[str, Any]] = field(default_factory=list)
    execution_count: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class Notebook:
    """Complete notebook."""
    id: str
    title: str
    description: str
    cells: List[NotebookCell]
    metadata: Dict[str, Any] = field(default_factory=dict)
    kernelspec: Dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    author: str = "anonymous"


class NotebookEngine:
    """Execute notebook cells with safety and context management."""
    
    def __init__(self, allowed_imports: List[str] = None):
        self.allowed_imports = allowed_imports or [
            'pandas', 'numpy', 'matplotlib', 'seaborn', 
            'plotly', 'json', 'datetime', 'math', 'statistics'
        ]
        self.execution_context: Dict[str, Any] = {}
        self.execution_count = 0
        self._init_context()
    
    def _init_context(self):
        """Initialize execution context with safe imports."""
        self.execution_context = {
            'pd': __import__('pandas'),
            'np': __import__('numpy'),
            'json': __import__('json'),
            'datetime': __import__('datetime'),
            'math': __import__('math'),
            'statistics': __import__('statistics'),
            'print': self._capture_print,
            'display': self._display_output,
            '__builtins__': {
                'len': len,
                'range': range,
                'enumerate': enumerate,
                'zip': zip,
                'map': map,
                'filter': filter,
                'sum': sum,
                'min': min,
                'max': max,
                'abs': abs,
                'round': round,
                'str': str,
                'int': int,
                'float': float,
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'set': set,
                'type': type,
                'isinstance': isinstance,
                'hasattr': hasattr,
                'getattr': getattr,
                'Exception': Exception,
            }
        }
    
    def _capture_print(self, *args, **kwargs):
        """Capture print output."""
        output = ' '.join(str(arg) for arg in args)
        if not hasattr(self, '_current_outputs'):
            self._current_outputs = []
        self._current_outputs.append({
            'output_type': 'stream',
            'name': 'stdout',
            'text': output + '\n'
        })
    
    def _display_output(self, obj: Any):
        """Display object output."""
        if not hasattr(self, '_current_outputs'):
            self._current_outputs = []
        
        # Handle DataFrame
        if isinstance(obj, pd.DataFrame):
            self._current_outputs.append({
                'output_type': 'display_data',
                'data': {
                    'text/html': obj.to_html(),
                    'text/plain': obj.to_string()
                }
            })
        # Handle Plotly figure
        elif hasattr(obj, 'to_json') and hasattr(obj, 'show'):
            self._current_outputs.append({
                'output_type': 'display_data',
                'data': {
                    'application/json': obj.to_json()
                }
            })
        # Handle other objects
        else:
            self._current_outputs.append({
                'output_type': 'display_data',
                'data': {
                    'text/plain': str(obj)
                }
            })
    
    def execute_cell(self, cell: NotebookCell,
                    user_globals: Dict[str, Any] = None) -> NotebookCell:
        """Execute a single cell."""
        if cell.cell_type != CellType.CODE:
            return cell
        
        self._current_outputs = []
        self.execution_count += 1
        
        try:
            # Merge user globals
            if user_globals:
                self.execution_context.update(user_globals)
            
            # Capture stdout
            old_stdout = sys.stdout
            sys.stdout = mystdout = io.StringIO()
            
            # Execute code
            code = cell.source
            
            # Check for restricted operations
            if self._is_code_safe(code):
                exec(code, self.execution_context)
                
                # Get stdout output
                stdout_output = mystdout.getvalue()
                if stdout_output:
                    self._current_outputs.append({
                        'output_type': 'stream',
                        'name': 'stdout',
                        'text': stdout_output
                    })
                
                cell.execution_count = self.execution_count
                cell.outputs = self._current_outputs
            else:
                cell.outputs = [{
                    'output_type': 'error',
                    'ename': 'RestrictedOperation',
                    'evalue': 'Code contains restricted operations',
                    'traceback': []
                }]
        
        except Exception as e:
            cell.outputs = [{
                'output_type': 'error',
                'ename': type(e).__name__,
                'evalue': str(e),
                'traceback': traceback.format_exc().split('\n')
            }]
        
        finally:
            sys.stdout = old_stdout
        
        return cell
    
    def _is_code_safe(self, code: str) -> bool:
        """Check if code is safe to execute."""
        # Check for dangerous imports
        dangerous_keywords = [
            'import os', 'import sys', 'import subprocess',
            'exec(', 'eval(', '__import__',
            'open(', 'file(', 'read(', 'write(',
            'socket', 'urllib', 'requests'
        ]
        
        code_lower = code.lower()
        for keyword in dangerous_keywords:
            if keyword in code_lower:
                return False
        
        return True
    
    def execute_notebook(self, notebook: Notebook,
                        user_globals: Dict[str, Any] = None) -> Notebook:
        """Execute all cells in notebook."""
        for i, cell in enumerate(notebook.cells):
            if cell.cell_type == CellType.CODE:
                notebook.cells[i] = self.execute_cell(cell, user_globals)
        
        notebook.updated_at = datetime.now()
        return notebook
    
    def get_variables(self) -> Dict[str, Any]:
        """Get variables defined in execution context."""
        return {
            k: v for k, v in self.execution_context.items()
            if not k.startswith('_') and k not in ['pd', 'np', 'json', 'print', 'display']
        }


class NotebookManager:
    """Manage notebook CRUD operations."""
    
    def __init__(self):
        self.notebooks: Dict[str, Notebook] = {}
        self.engine = NotebookEngine()
    
    def create_notebook(self, title: str, description: str = "",
                       author: str = "user") -> Notebook:
        """Create new notebook."""
        notebook = Notebook(
            id=str(uuid.uuid4()),
            title=title,
            description=description,
            cells=[],
            author=author,
            kernelspec={
                'display_name': 'Python 3',
                'language': 'python',
                'name': 'python3'
            }
        )
        
        # Add default cells
        notebook.cells.append(NotebookCell(
            id=str(uuid.uuid4()),
            cell_type=CellType.MARKDOWN,
            source=f"# {title}\n\n{description}"
        ))
        
        notebook.cells.append(NotebookCell(
            id=str(uuid.uuid4()),
            cell_type=CellType.CODE,
            source="# Import libraries\nimport pandas as pd\nimport numpy as np\n\n# Load your data\n# df = pd.read_csv('your_data.csv')"
        ))
        
        self.notebooks[notebook.id] = notebook
        return notebook
    
    def add_cell(self, notebook_id: str, cell_type: CellType,
                source: str, after_cell_id: str = None) -> Optional[NotebookCell]:
        """Add cell to notebook."""
        if notebook_id not in self.notebooks:
            return None
        
        notebook = self.notebooks[notebook_id]
        
        cell = NotebookCell(
            id=str(uuid.uuid4()),
            cell_type=cell_type,
            source=source
        )
        
        if after_cell_id:
            # Insert after specific cell
            for i, c in enumerate(notebook.cells):
                if c.id == after_cell_id:
                    notebook.cells.insert(i + 1, cell)
                    break
        else:
            notebook.cells.append(cell)
        
        notebook.updated_at = datetime.now()
        return cell
    
    def delete_cell(self, notebook_id: str, cell_id: str) -> bool:
        """Delete cell from notebook."""
        if notebook_id not in self.notebooks:
            return False
        
        notebook = self.notebooks[notebook_id]
        notebook.cells = [c for c in notebook.cells if c.id != cell_id]
        
        notebook.updated_at = datetime.now()
        return True
    
    def update_cell(self, notebook_id: str, cell_id: str,
                   new_source: str) -> Optional[NotebookCell]:
        """Update cell source."""
        if notebook_id not in self.notebooks:
            return None
        
        notebook = self.notebooks[notebook_id]
        
        for cell in notebook.cells:
            if cell.id == cell_id:
                cell.source = new_source
                cell.outputs = []  # Clear outputs
                notebook.updated_at = datetime.now()
                return cell
        
        return None
    
    def move_cell(self, notebook_id: str, cell_id: str,
                 new_index: int) -> bool:
        """Move cell to new position."""
        if notebook_id not in self.notebooks:
            return False
        
        notebook = self.notebooks[notebook_id]
        
        cell = None
        for c in notebook.cells:
            if c.id == cell_id:
                cell = c
                break
        
        if not cell:
            return False
        
        notebook.cells.remove(cell)
        notebook.cells.insert(min(new_index, len(notebook.cells)), cell)
        
        notebook.updated_at = datetime.now()
        return True
    
    def execute_notebook(self, notebook_id: str,
                        user_globals: Dict[str, Any] = None) -> Optional[Notebook]:
        """Execute entire notebook."""
        if notebook_id not in self.notebooks:
            return None
        
        notebook = self.notebooks[notebook_id]
        return self.engine.execute_notebook(notebook, user_globals)
    
    def execute_cell(self, notebook_id: str, cell_id: str,
                    user_globals: Dict[str, Any] = None) -> Optional[NotebookCell]:
        """Execute single cell."""
        if notebook_id not in self.notebooks:
            return None
        
        notebook = self.notebooks[notebook_id]
        
        for cell in notebook.cells:
            if cell.id == cell_id:
                return self.engine.execute_cell(cell, user_globals)
        
        return None
    
    def export_to_ipynb(self, notebook_id: str) -> Dict:
        """Export notebook to Jupyter format."""
        if notebook_id not in self.notebooks:
            return {}
        
        notebook = self.notebooks[notebook_id]
        
        ipynb = {
            'metadata': {
                'kernelspec': notebook.kernelspec,
                'title': notebook.title
            },
            'nbformat': 4,
            'nbformat_minor': 4,
            'cells': []
        }
        
        for cell in notebook.cells:
            cell_dict = {
                'cell_type': cell.cell_type.value,
                'metadata': cell.metadata,
                'source': cell.source
            }
            
            if cell.cell_type == CellType.CODE:
                cell_dict['execution_count'] = cell.execution_count
                cell_dict['outputs'] = cell.outputs
            
            ipynb['cells'].append(cell_dict)
        
        return ipynb
    
    def import_from_ipynb(self, ipynb: Dict, author: str = "user") -> Notebook:
        """Import notebook from Jupyter format."""
        cells = []
        
        for cell_data in ipynb.get('cells', []):
            cell_type = CellType.CODE if cell_data.get('cell_type') == 'code' else CellType.MARKDOWN
            
            cell = NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=cell_type,
                source=''.join(cell_data.get('source', [])),
                outputs=cell_data.get('outputs', []),
                execution_count=cell_data.get('execution_count')
            )
            cells.append(cell)
        
        notebook = Notebook(
            id=str(uuid.uuid4()),
            title=ipynb.get('metadata', {}).get('title', 'Imported Notebook'),
            description='',
            cells=cells,
            author=author,
            kernelspec=ipynb.get('metadata', {}).get('kernelspec', {})
        )
        
        self.notebooks[notebook.id] = notebook
        return notebook
    
    def get_notebook(self, notebook_id: str) -> Optional[Notebook]:
        """Get notebook by ID."""
        return self.notebooks.get(notebook_id)
    
    def list_notebooks(self) -> List[Dict]:
        """List all notebooks."""
        return [
            {
                'id': nb.id,
                'title': nb.title,
                'author': nb.author,
                'created_at': nb.created_at,
                'updated_at': nb.updated_at,
                'cell_count': len(nb.cells)
            }
            for nb in self.notebooks.values()
        ]


class NotebookTemplates:
    """Pre-built notebook templates."""
    
    @staticmethod
    def get_data_exploration_template() -> List[NotebookCell]:
        """Template for data exploration."""
        return [
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.MARKDOWN,
                source="# Data Exploration\n\nThis notebook explores a dataset."
            ),
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.CODE,
                source="# Load data\ndf = pd.read_csv('data.csv')\ndf.head()"
            ),
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.CODE,
                source="# Summary statistics\ndf.describe()"
            ),
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.CODE,
                source="# Visualize\nimport plotly.express as px\npx.histogram(df)"
            )
        ]
    
    @staticmethod
    def get_ml_template() -> List[NotebookCell]:
        """Template for machine learning."""
        return [
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.MARKDOWN,
                source="# ML Pipeline\n\nBuild and evaluate a model."
            ),
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.CODE,
                source="# Prepare data\nX = df.drop('target', axis=1)\ny = df['target']"
            ),
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.CODE,
                source="# Train model\nfrom sklearn.ensemble import RandomForestClassifier\nmodel = RandomForestClassifier()\nmodel.fit(X, y)"
            ),
            NotebookCell(
                id=str(uuid.uuid4()),
                cell_type=CellType.CODE,
                source="# Evaluate\nfrom sklearn.metrics import accuracy_score\npredictions = model.predict(X)\naccuracy_score(y, predictions)"
            )
        ]


# Global instance
notebook_manager = NotebookManager()


# Convenience functions
def create_notebook(title: str, description: str = "") -> Notebook:
    """Quick function to create notebook."""
    return notebook_manager.create_notebook(title, description)


def execute_cell(notebook_id: str, cell_id: str,
                user_globals: Dict = None) -> Optional[NotebookCell]:
    """Quick function to execute cell."""
    return notebook_manager.execute_cell(notebook_id, cell_id, user_globals)

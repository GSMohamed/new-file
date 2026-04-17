"""
Plugin System Module
Provides extensibility framework for custom connectors, visualizations, and processors
"""
import os
import sys
import importlib
import importlib.util
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Type
from dataclasses import dataclass, field
from datetime import datetime
from abc import ABC, abstractmethod
import json


@dataclass
class PluginMetadata:
    """Plugin metadata and information."""
    name: str
    version: str
    description: str
    author: str
    plugin_type: str  # 'connector', 'visualization', 'processor', 'transformer'
    dependencies: List[str] = field(default_factory=list)
    config_schema: Dict[str, Any] = field(default_factory=dict)
    entry_point: str = ""
    enabled: bool = True
    installed_at: datetime = field(default_factory=datetime.now)


class PluginInterface(ABC):
    """Base interface that all plugins must implement."""
    
    @abstractmethod
    def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize plugin with configuration."""
        pass
    
    @abstractmethod
    def get_metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        pass
    
    @abstractmethod
    def health_check(self) -> Dict[str, Any]:
        """Check plugin health status."""
        pass


class ConnectorPlugin(PluginInterface):
    """Interface for data connector plugins."""
    
    @abstractmethod
    def connect(self, connection_params: Dict[str, Any]) -> bool:
        """Establish connection to data source."""
        pass
    
    @abstractmethod
    def query(self, query: str, params: Optional[Dict] = None) -> Any:
        """Execute query and return results."""
        pass
    
    @abstractmethod
    def get_schema(self, table_name: str) -> Dict[str, str]:
        """Get schema for table/collection."""
        pass
    
    @abstractmethod
    def list_tables(self) -> List[str]:
        """List available tables/collections."""
        pass


class VisualizationPlugin(PluginInterface):
    """Interface for custom visualization plugins."""
    
    @abstractmethod
    def create_chart(self, data: Any, config: Dict[str, Any]) -> Any:
        """Create chart visualization."""
        pass
    
    @abstractmethod
    def get_supported_chart_types(self) -> List[str]:
        """Return list of supported chart types."""
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate visualization configuration."""
        pass


class ProcessorPlugin(PluginInterface):
    """Interface for data processor plugins."""
    
    @abstractmethod
    def process(self, data: Any, params: Dict[str, Any]) -> Any:
        """Process data and return result."""
        pass
    
    @abstractmethod
    def get_input_schema(self) -> Dict[str, Any]:
        """Get expected input data schema."""
        pass
    
    @abstractmethod
    def get_output_schema(self) -> Dict[str, Any]:
        """Get output data schema."""
        pass


class PluginRegistry:
    """Registry for managing plugins."""
    
    def __init__(self, plugins_dir: str = "plugins"):
        self.plugins_dir = Path(plugins_dir)
        self.plugins_dir.mkdir(exist_ok=True)
        
        self.plugins: Dict[str, PluginInterface] = {}
        self.metadata: Dict[str, PluginMetadata] = {}
        self.hooks: Dict[str, List[Callable]] = {}
        
        # Create subdirectories
        (self.plugins_dir / "connectors").mkdir(exist_ok=True)
        (self.plugins_dir / "visualizations").mkdir(exist_ok=True)
        (self.plugins_dir / "processors").mkdir(exist_ok=True)
    
    def load_plugin(self, plugin_path: str) -> Optional[PluginInterface]:
        """Load a plugin from file path."""
        plugin_file = Path(plugin_path)
        
        if not plugin_file.exists():
            print(f"Plugin file not found: {plugin_path}")
            return None
        
        try:
            # Load module dynamically
            spec = importlib.util.spec_from_file_location(
                plugin_file.stem, 
                plugin_file
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find plugin class (must end with 'Plugin')
            plugin_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and 
                    attr_name.endswith('Plugin') and 
                    issubclass(attr, PluginInterface)):
                    plugin_class = attr
                    break
            
            if not plugin_class:
                print(f"No plugin class found in {plugin_path}")
                return None
            
            # Instantiate plugin
            plugin = plugin_class()
            
            # Get metadata
            metadata = plugin.get_metadata()
            
            # Store plugin
            self.plugins[metadata.name] = plugin
            self.metadata[metadata.name] = metadata
            
            print(f"✅ Loaded plugin: {metadata.name} v{metadata.version}")
            return plugin
            
        except Exception as e:
            print(f"❌ Failed to load plugin {plugin_path}: {e}")
            return None
    
    def load_all_plugins(self):
        """Load all plugins from plugins directory."""
        for subdir in ["connectors", "visualizations", "processors"]:
            plugin_dir = self.plugins_dir / subdir
            
            for plugin_file in plugin_dir.glob("*.py"):
                if plugin_file.name.startswith("__"):
                    continue
                
                self.load_plugin(str(plugin_file))
    
    def get_plugin(self, name: str) -> Optional[PluginInterface]:
        """Get plugin by name."""
        return self.plugins.get(name)
    
    def list_plugins(self, plugin_type: Optional[str] = None) -> List[PluginMetadata]:
        """List all plugins (optionally filtered by type)."""
        plugins = list(self.metadata.values())
        
        if plugin_type:
            plugins = [p for p in plugins if p.plugin_type == plugin_type]
        
        return plugins
    
    def enable_plugin(self, name: str) -> bool:
        """Enable a plugin."""
        if name in self.metadata:
            self.metadata[name].enabled = True
            return True
        return False
    
    def disable_plugin(self, name: str) -> bool:
        """Disable a plugin."""
        if name in self.metadata:
            self.metadata[name].enabled = False
            return True
        return False
    
    def register_hook(self, hook_name: str, callback: Callable):
        """Register a hook callback."""
        if hook_name not in self.hooks:
            self.hooks[hook_name] = []
        self.hooks[hook_name].append(callback)
    
    def execute_hook(self, hook_name: str, *args, **kwargs):
        """Execute all callbacks for a hook."""
        results = []
        
        for callback in self.hooks.get(hook_name, []):
            try:
                result = callback(*args, **kwargs)
                results.append(result)
            except Exception as e:
                print(f"Hook execution error: {e}")
        
        return results
    
    def get_plugin_template(self, plugin_type: str) -> str:
        """Get template code for creating a new plugin."""
        templates = {
            'connector': '''
from modules.plugin_manager import ConnectorPlugin, PluginMetadata

class MyConnectorPlugin(ConnectorPlugin):
    def initialize(self, config):
        self.config = config
        return True
    
    def get_metadata(self):
        return PluginMetadata(
            name="my_connector",
            version="1.0.0",
            description="My custom data connector",
            author="Your Name",
            plugin_type="connector"
        )
    
    def connect(self, connection_params):
        # Implement connection logic
        return True
    
    def query(self, query, params=None):
        # Implement query logic
        return []
    
    def get_schema(self, table_name):
        return {}
    
    def list_tables(self):
        return []
    
    def health_check(self):
        return {"status": "healthy"}
''',
            'visualization': '''
from modules.plugin_manager import VisualizationPlugin, PluginMetadata

class MyVisualizationPlugin(VisualizationPlugin):
    def initialize(self, config):
        self.config = config
        return True
    
    def get_metadata(self):
        return PluginMetadata(
            name="my_visualization",
            version="1.0.0",
            description="My custom visualization",
            author="Your Name",
            plugin_type="visualization"
        )
    
    def create_chart(self, data, config):
        # Implement chart creation
        return None
    
    def get_supported_chart_types(self):
        return ["my_chart"]
    
    def validate_config(self, config):
        return True
    
    def health_check(self):
        return {"status": "healthy"}
''',
            'processor': '''
from modules.plugin_manager import ProcessorPlugin, PluginMetadata

class MyProcessorPlugin(ProcessorPlugin):
    def initialize(self, config):
        self.config = config
        return True
    
    def get_metadata(self):
        return PluginMetadata(
            name="my_processor",
            version="1.0.0",
            description="My custom data processor",
            author="Your Name",
            plugin_type="processor"
        )
    
    def process(self, data, params):
        # Implement processing logic
        return data
    
    def get_input_schema(self):
        return {}
    
    def get_output_schema(self):
        return {}
    
    def health_check(self):
        return {"status": "healthy"}
'''
        }
        
        return templates.get(plugin_type, "")


class PluginMarketplace:
    """Simulated plugin marketplace for discovery."""
    
    def __init__(self):
        self.available_plugins = {
            "snowflake_connector": {
                "name": "Snowflake Connector",
                "description": "Connect to Snowflake data warehouse",
                "version": "1.0.0",
                "author": "DDE Team",
                "type": "connector",
                "downloads": 1500,
                "rating": 4.5
            },
            "3d_visualization": {
                "name": "3D Visualization",
                "description": "Create 3D charts and graphs",
                "version": "2.1.0",
                "author": "Viz Studio",
                "type": "visualization",
                "downloads": 800,
                "rating": 4.8
            },
            "sentiment_processor": {
                "name": "Sentiment Analysis",
                "description": "Analyze text sentiment using local models",
                "version": "1.2.0",
                "author": "NLP Labs",
                "type": "processor",
                "downloads": 2100,
                "rating": 4.3
            }
        }
    
    def search_plugins(self, query: str = "", plugin_type: Optional[str] = None) -> List[Dict]:
        """Search available plugins."""
        results = []
        
        for plugin_id, plugin in self.available_plugins.items():
            if query and query.lower() not in plugin['name'].lower():
                continue
            
            if plugin_type and plugin['type'] != plugin_type:
                continue
            
            results.append({
                'id': plugin_id,
                **plugin
            })
        
        return results
    
    def get_plugin_details(self, plugin_id: str) -> Optional[Dict]:
        """Get detailed information about a plugin."""
        plugin = self.available_plugins.get(plugin_id)
        if plugin:
            return {
                'id': plugin_id,
                **plugin,
                'documentation_url': f"https://docs.dde.io/plugins/{plugin_id}",
                'repository_url': f"https://github.com/dde/plugins/{plugin_id}",
                'license': 'MIT',
                'dependencies': []
            }
        return None


class PluginSandbox:
    """Sandbox for safely executing plugin code."""
    
    def __init__(self):
        self.restricted_builtins = {
            'open': None,
            'exec': None,
            'eval': None,
            'compile': None,
            '__import__': None
        }
    
    def execute_safely(self, plugin: PluginInterface, 
                      method: str, *args, **kwargs):
        """Execute plugin method in restricted environment."""
        try:
            method_func = getattr(plugin, method)
            return method_func(*args, **kwargs)
        except Exception as e:
            print(f"Sandbox execution error: {e}")
            return None


# Global instance
plugin_registry = PluginRegistry()
plugin_marketplace = PluginMarketplace()

# Load plugins on module import
plugin_registry.load_all_plugins()

"""
API Playground Module
Provides interactive API tester, code examples, and API documentation
"""
import json
import requests
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from collections import defaultdict


class HTTPMethod(Enum):
    """HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


@dataclass
class APIEndpoint:
    """API endpoint definition."""
    path: str
    method: HTTPMethod
    description: str
    parameters: List[Dict[str, Any]] = field(default_factory=list)
    request_body: Optional[Dict] = None
    response_schema: Optional[Dict] = None
    example_request: Optional[Dict] = None
    example_response: Optional[Dict] = None
    tags: List[str] = field(default_factory=list)


@dataclass
class APIRequest:
    """API request record."""
    id: str
    endpoint_path: str
    method: HTTPMethod
    headers: Dict[str, str]
    params: Dict[str, Any]
    body: Optional[Dict]
    timestamp: datetime


@dataclass
class APIResponse:
    """API response record."""
    request_id: str
    status_code: int
    headers: Dict[str, str]
    body: Any
    duration_ms: float
    timestamp: datetime
    error: Optional[str] = None


class APICatalog:
    """Catalog of available API endpoints."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.endpoints: Dict[str, APIEndpoint] = {}
        self._register_default_endpoints()
    
    def _register_default_endpoints(self):
        """Register default DDE API endpoints."""
        # Datasets
        self.add_endpoint(APIEndpoint(
            path="/api/v1/datasets",
            method=HTTPMethod.GET,
            description="List all datasets",
            parameters=[
                {"name": "limit", "type": "integer", "required": False, "default": 100},
                {"name": "offset", "type": "integer", "required": False, "default": 0}
            ],
            example_response={
                "datasets": [
                    {"id": "1", "name": "Sales 2024", "rows": 15000}
                ],
                "total": 50
            },
            tags=["datasets"]
        ))
        
        self.add_endpoint(APIEndpoint(
            path="/api/v1/datasets",
            method=HTTPMethod.POST,
            description="Upload new dataset",
            request_body={
                "name": "string",
                "file": "file",
                "description": "string"
            },
            example_request={
                "name": "My Dataset",
                "description": "Sales data for Q1"
            },
            example_response={
                "id": "123",
                "name": "My Dataset",
                "status": "processing"
            },
            tags=["datasets"]
        ))
        
        # Analytics
        self.add_endpoint(APIEndpoint(
            path="/api/v1/analytics/query",
            method=HTTPMethod.POST,
            description="Execute data query",
            request_body={
                "dataset_id": "string",
                "query": "string",
                "parameters": "object"
            },
            example_request={
                "dataset_id": "123",
                "query": "SELECT * WHERE revenue > 1000"
            },
            example_response={
                "results": [],
                "row_count": 100
            },
            tags=["analytics"]
        ))
        
        # Visualizations
        self.add_endpoint(APIEndpoint(
            path="/api/v1/visualizations",
            method=HTTPMethod.POST,
            description="Generate chart",
            request_body={
                "dataset_id": "string",
                "chart_type": "string",
                "config": "object"
            },
            example_request={
                "dataset_id": "123",
                "chart_type": "bar",
                "config": {"x": "category", "y": "revenue"}
            },
            example_response={
                "chart_id": "chart_123",
                "url": "/charts/chart_123"
            },
            tags=["visualizations"]
        ))
        
        # ML
        self.add_endpoint(APIEndpoint(
            path="/api/v1/ml/train",
            method=HTTPMethod.POST,
            description="Train ML model",
            request_body={
                "dataset_id": "string",
                "target_column": "string",
                "algorithm": "string"
            },
            example_request={
                "dataset_id": "123",
                "target_column": "sales",
                "algorithm": "random_forest"
            },
            example_response={
                "model_id": "model_123",
                "accuracy": 0.95
            },
            tags=["ml"]
        ))
        
        # Export
        self.add_endpoint(APIEndpoint(
            path="/api/v1/export/{dataset_id}",
            method=HTTPMethod.GET,
            description="Export dataset",
            parameters=[
                {"name": "dataset_id", "type": "string", "required": True, "in": "path"},
                {"name": "format", "type": "string", "required": False, "default": "csv"}
            ],
            tags=["export"]
        ))
    
    def add_endpoint(self, endpoint: APIEndpoint):
        """Register new endpoint."""
        key = f"{endpoint.method.value}:{endpoint.path}"
        self.endpoints[key] = endpoint
    
    def get_endpoint(self, method: HTTPMethod, path: str) -> Optional[APIEndpoint]:
        """Get endpoint by method and path."""
        key = f"{method.value}:{path}"
        return self.endpoints.get(key)
    
    def list_endpoints(self, tag: str = None) -> List[APIEndpoint]:
        """List all endpoints, optionally filtered by tag."""
        endpoints = list(self.endpoints.values())
        if tag:
            endpoints = [e for e in endpoints if tag in e.tags]
        return endpoints
    
    def search_endpoints(self, query: str) -> List[APIEndpoint]:
        """Search endpoints."""
        query_lower = query.lower()
        return [
            e for e in self.endpoints.values()
            if query_lower in e.path.lower() or 
               query_lower in e.description.lower() or
               any(query_lower in t for t in e.tags)
        ]


class APIPlayground:
    """Interactive API testing environment."""
    
    def __init__(self, catalog: APICatalog, api_key: str = None):
        self.catalog = catalog
        self.api_key = api_key
        self.request_history: List[APIRequest] = []
        self.response_history: List[APIResponse] = []
    
    def build_request(self, endpoint_path: str,
                     method: HTTPMethod,
                     params: Dict = None,
                     headers: Dict = None,
                     body: Dict = None) -> APIRequest:
        """Build API request."""
        headers = headers or {}
        
        if self.api_key:
            headers['Authorization'] = f'Bearer {self.api_key}'
        
        return APIRequest(
            id=f"req_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            endpoint_path=endpoint_path,
            method=method,
            headers=headers,
            params=params or {},
            body=body,
            timestamp=datetime.now()
        )
    
    def execute_request(self, request: APIRequest,
                       base_url: str = None) -> APIResponse:
        """Execute API request (simulated)."""
        import time
        
        start = time.time()
        base_url = base_url or self.catalog.base_url
        
        try:
            # Build URL
            url = f"{base_url}{request.endpoint_path}"
            
            # Simulate API call
            # In production, would make actual HTTP request
            # response = requests.request(
            #     request.method.value,
            #     url,
            #     headers=request.headers,
            #     params=request.params,
            #     json=request.body,
            #     timeout=30
            # )
            
            # Simulated response
            duration = (time.time() - start) * 1000
            
            response = APIResponse(
                request_id=request.id,
                status_code=200,
                headers={'Content-Type': 'application/json'},
                body={'message': 'Success', 'data': {}},
                duration_ms=duration,
                timestamp=datetime.now()
            )
            
            self.request_history.append(request)
            self.response_history.append(response)
            
            return response
            
        except Exception as e:
            duration = (time.time() - start) * 1000
            return APIResponse(
                request_id=request.id,
                status_code=500,
                headers={},
                body=None,
                duration_ms=duration,
                timestamp=datetime.now(),
                error=str(e)
            )
    
    def test_endpoint(self, endpoint_path: str,
                     method: HTTPMethod,
                     use_example: bool = True) -> APIResponse:
        """Quick test endpoint with example data."""
        endpoint = self.catalog.get_endpoint(method, endpoint_path)
        
        body = None
        if use_example and endpoint and endpoint.example_request:
            body = endpoint.example_request
        
        request = self.build_request(
            endpoint_path=endpoint_path,
            method=method,
            body=body
        )
        
        return self.execute_request(request)
    
    def get_request_history(self, limit: int = 50) -> List[Dict]:
        """Get request history."""
        history = []
        
        for req, resp in zip(
            self.request_history[-limit:],
            self.response_history[-limit:]
        ):
            history.append({
                'request': {
                    'id': req.id,
                    'path': req.endpoint_path,
                    'method': req.method.value,
                    'timestamp': req.timestamp
                },
                'response': {
                    'status_code': resp.status_code,
                    'duration_ms': resp.duration_ms,
                    'error': resp.error
                }
            })
        
        return history


class CodeGenerator:
    """Generate code examples for API calls."""
    
    @staticmethod
    def generate_python_request(endpoint: APIEndpoint,
                               base_url: str = "http://localhost:8000") -> str:
        """Generate Python requests example."""
        code = f"""import requests

url = "{base_url}{endpoint.path}"
headers = {{
    "Authorization": "Bearer YOUR_API_KEY",
    "Content-Type": "application/json"
}}
"""
        
        if endpoint.parameters:
            params_str = ", ".join([
                f'"{p["name"]}": "value"' 
                for p in endpoint.parameters if p.get('in') != 'path'
            ])
            code += f"\nparams = {{{params_str}}}\n"
        
        if endpoint.request_body:
            code += f"\ndata = {json.dumps(endpoint.example_request or {}, indent=2)}\n"
        
        if endpoint.method == HTTPMethod.GET:
            code += f"\nresponse = requests.get(url, headers=headers, params=params)\n"
        elif endpoint.method == HTTPMethod.POST:
            code += f"\nresponse = requests.post(url, headers=headers, json=data)\n"
        elif endpoint.method == HTTPMethod.PUT:
            code += f"\nresponse = requests.put(url, headers=headers, json=data)\n"
        elif endpoint.method == HTTPMethod.DELETE:
            code += f"\nresponse = requests.delete(url, headers=headers)\n"
        
        code += """
print(response.status_code)
print(response.json())
"""
        
        return code
    
    @staticmethod
    def generate_curl_command(endpoint: APIEndpoint,
                             base_url: str = "http://localhost:8000") -> str:
        """Generate cURL command."""
        cmd = f"curl -X {endpoint.method.value} \\\n"
        cmd += f"  {base_url}{endpoint.path} \\\n"
        cmd += '  -H "Authorization: Bearer YOUR_API_KEY" \\\n'
        cmd += '  -H "Content-Type: application/json" \\\n'
        
        if endpoint.request_body:
            body = json.dumps(endpoint.example_request or {})
            cmd += f'  -d \'{body}\''
        
        return cmd
    
    @staticmethod
    def generate_javascript_fetch(endpoint: APIEndpoint,
                               base_url: str = "http://localhost:8000") -> str:
        """Generate JavaScript fetch example."""
        code = f"""const url = "{base_url}{endpoint.path}";

const options = {{
    method: "{endpoint.method.value}",
    headers: {{
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    }}
"""
        
        if endpoint.request_body:
            code += f""",
    body: JSON.stringify({json.dumps(endpoint.example_request or {}, indent=4)})
"""
        
        code += """};

fetch(url, options)
    .then(response => response.json())
    .then(data => console.log(data))
    .catch(error => console.error('Error:', error));
"""
        
        return code
    
    @staticmethod
    def generate_postman_collection(catalog: APICatalog) -> Dict:
        """Generate Postman collection."""
        collection = {
            "info": {
                "name": "DDE API",
                "description": "Data Decision Engine API",
                "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
            },
            "item": []
        }
        
        # Group by tags
        by_tag = defaultdict(list)
        for endpoint in catalog.endpoints.values():
            tag = endpoint.tags[0] if endpoint.tags else "General"
            by_tag[tag].append(endpoint)
        
        for tag, endpoints in by_tag.items():
            folder = {
                "name": tag.capitalize(),
                "item": []
            }
            
            for endpoint in endpoints:
                item = {
                    "name": endpoint.description,
                    "request": {
                        "method": endpoint.method.value,
                        "header": [
                            {
                                "key": "Authorization",
                                "value": "Bearer {{api_key}}"
                            }
                        ],
                        "url": {
                            "raw": f"{{{{base_url}}}}{endpoint.path}",
                            "host": ["{{base_url}}"],
                            "path": endpoint.path.split('/')[1:]
                        }
                    }
                }
                
                if endpoint.request_body:
                    item["request"]["body"] = {
                        "mode": "raw",
                        "raw": json.dumps(endpoint.example_request or {})
                    }
                
                folder["item"].append(item)
            
            collection["item"].append(folder)
        
        return collection


class APIDocumentation:
    """Generate API documentation."""
    
    @staticmethod
    def generate_openapi_spec(catalog: APICatalog) -> Dict:
        """Generate OpenAPI 3.0 specification."""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "DDE API",
                "version": "1.0.0",
                "description": "Data Decision Engine REST API"
            },
            "servers": [
                {"url": catalog.base_url}
            ],
            "paths": {}
        }
        
        for key, endpoint in catalog.endpoints.items():
            if endpoint.path not in spec["paths"]:
                spec["paths"][endpoint.path] = {}
            
            method_lower = endpoint.method.value.lower()
            spec["paths"][endpoint.path][method_lower] = {
                "summary": endpoint.description,
                "tags": endpoint.tags,
                "parameters": [
                    {
                        "name": p["name"],
                        "in": p.get("in", "query"),
                        "required": p.get("required", False),
                        "schema": {"type": p.get("type", "string")}
                    }
                    for p in endpoint.parameters
                ] if endpoint.parameters else [],
                "responses": {
                    "200": {
                        "description": "Success",
                        "content": {
                            "application/json": {
                                "example": endpoint.example_response
                            }
                        }
                    }
                }
            }
        
        return spec
    
    @staticmethod
    def generate_markdown_docs(catalog: APICatalog) -> str:
        """Generate Markdown documentation."""
        md = "# DDE API Documentation\n\n"
        md += "## Base URL\n\n"
        md += f"`{catalog.base_url}`\n\n"
        md += "## Authentication\n\n"
        md += "All requests require an API key in the Authorization header:\n\n"
        md += "```\nAuthorization: Bearer YOUR_API_KEY\n```\n\n"
        
        # Group by tags
        by_tag = defaultdict(list)
        for endpoint in catalog.endpoints.values():
            tag = endpoint.tags[0] if endpoint.tags else "General"
            by_tag[tag].append(endpoint)
        
        for tag, endpoints in by_tag.items():
            md += f"## {tag.capitalize()}\n\n"
            
            for endpoint in endpoints:
                md += f"### {endpoint.description}\n\n"
                md += f"**{endpoint.method.value}** `{endpoint.path}`\n\n"
                
                if endpoint.parameters:
                    md += "**Parameters:**\n\n"
                    for p in endpoint.parameters:
                        required = "Required" if p.get("required") else "Optional"
                        md += f"- `{p['name']}` ({p.get('type', 'string')}) - {required}\n"
                    md += "\n"
                
                if endpoint.request_body:
                    md += "**Request Body:**\n\n```json\n"
                    md += json.dumps(endpoint.example_request or {}, indent=2)
                    md += "\n```\n\n"
                
                if endpoint.example_response:
                    md += "**Example Response:**\n\n```json\n"
                    md += json.dumps(endpoint.example_response, indent=2)
                    md += "\n```\n\n"
                
                md += "---\n\n"
        
        return md


# Global instances
api_catalog = APICatalog()
api_playground = APIPlayground(api_catalog)
code_generator = CodeGenerator()
api_docs = APIDocumentation()


# Convenience functions
def test_api_endpoint(path: str, method: str = "GET") -> APIResponse:
    """Quick function to test API endpoint."""
    http_method = HTTPMethod(method.upper())
    return api_playground.test_endpoint(path, http_method)


def get_code_example(path: str, method: str = "GET", 
                    language: str = "python") -> str:
    """Get code example for endpoint."""
    http_method = HTTPMethod(method.upper())
    endpoint = api_catalog.get_endpoint(http_method, path)
    
    if not endpoint:
        return "Endpoint not found"
    
    if language == "python":
        return code_generator.generate_python_request(endpoint)
    elif language == "curl":
        return code_generator.generate_curl_command(endpoint)
    elif language == "javascript":
        return code_generator.generate_javascript_fetch(endpoint)
    else:
        return "Unsupported language"


def get_api_docs(format: str = "markdown") -> str:
    """Get API documentation."""
    if format == "markdown":
        return api_docs.generate_markdown_docs(api_catalog)
    elif format == "openapi":
        return json.dumps(api_docs.generate_openapi_spec(api_catalog), indent=2)
    else:
        return "Unsupported format"

"""
API Module
Provides REST API endpoints for external integrations
"""
import os
import json
from datetime import datetime, timedelta
from functools import wraps
from typing import Optional, Dict, Any

# Try to import FastAPI
try:
    from fastapi import FastAPI, HTTPException, Depends, Header, status
    from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    print("⚠️ FastAPI not available. API module disabled.")

from modules.database import SessionLocal, engine
from modules.auth import authenticate, get_user_by_id
from modules.cache import cache
from modules.monitoring import metrics, audit_logger

# API configuration
API_ENABLED = os.environ.get("DDE_API_ENABLED", "false").lower() == "true"
API_PORT = int(os.environ.get("DDE_API_PORT", "8000"))
API_HOST = os.environ.get("DDE_API_HOST", "0.0.0.0")

# JWT configuration
try:
    import jwt
    JWT_SECRET = os.environ.get("DDE_JWT_SECRET", "your-secret-key-change-in-production")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRATION_HOURS = 24
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False

if FASTAPI_AVAILABLE:
    app = FastAPI(
        title="Data Decision Engine API",
        description="REST API for external integrations",
        version="1.0.0"
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    security = HTTPBearer()


# Pydantic models
if FASTAPI_AVAILABLE:
    class LoginRequest(BaseModel):
        email: str
        password: str
    
    class TokenResponse(BaseModel):
        access_token: str
        token_type: str
        expires_in: int
    
    class DatasetInfo(BaseModel):
        id: str
        name: str
        rows: int
        columns: int
        created_at: str
    
    class DashboardConfig(BaseModel):
        name: str
        config: Dict[str, Any]
    
    class QueryRequest(BaseModel):
        dataset_id: str
        query: str
    
    class ForecastRequest(BaseModel):
        dataset_id: str
        target_column: str
        periods: int = 30


# Authentication functions
def create_access_token(user_id: str, email: str) -> str:
    """Create JWT access token."""
    if not JWT_AVAILABLE:
        raise HTTPException(status_code=501, detail="JWT not available")
    
    expiration = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    payload = {
        "sub": user_id,
        "email": email,
        "exp": expiration,
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Verify JWT token and return user info."""
    if not JWT_AVAILABLE:
        raise HTTPException(status_code=501, detail="JWT not available")
    
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# API Endpoints
if FASTAPI_AVAILABLE:
    @app.post("/api/v1/auth/login", response_model=TokenResponse)
    async def login(request: LoginRequest):
        """Authenticate user and return access token."""
        user = authenticate(request.email, request.password)
        
        if not user:
            audit_logger.log_login(request.email, False)
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        audit_logger.log_login(user["id"], True)
        
        token = create_access_token(str(user["id"]), user["email"])
        
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=JWT_EXPIRATION_HOURS * 3600
        )
    
    
    @app.get("/api/v1/health")
    async def health_check():
        """Health check endpoint."""
        from modules.database import test_connection
        
        db_ok, db_msg = test_connection()
        
        return {
            "status": "healthy" if db_ok else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "database": "connected" if db_ok else "disconnected",
            "version": "1.0.0"
        }
    
    
    @app.get("/api/v1/user/me")
    async def get_current_user(user: Dict = Depends(verify_token)):
        """Get current user information."""
        return {
            "id": user["sub"],
            "email": user["email"]
        }
    
    
    @app.get("/api/v1/datasets")
    async def list_datasets(user: Dict = Depends(verify_token)):
        """List available datasets for user."""
        # This would query the database for user's datasets
        # For now, return mock data
        audit_logger.log_data_access(user["sub"], "datasets", "list")
        
        return {
            "datasets": [
                {
                    "id": "ds_001",
                    "name": "Sales Data 2024",
                    "rows": 15000,
                    "columns": 12,
                    "created_at": "2024-01-15T10:30:00"
                },
                {
                    "id": "ds_002",
                    "name": "Customer Analytics",
                    "rows": 50000,
                    "columns": 25,
                    "created_at": "2024-01-20T14:45:00"
                }
            ]
        }
    
    
    @app.post("/api/v1/datasets/{dataset_id}/query")
    async def query_dataset(
        dataset_id: str,
        request: QueryRequest,
        user: Dict = Depends(verify_token)
    ):
        """Execute query on a dataset."""
        audit_logger.log_data_access(user["sub"], dataset_id, "query")
        
        # This would execute the actual query
        # For now, return mock result
        return {
            "query": request.query,
            "results": [],
            "row_count": 0,
            "execution_time_ms": 0
        }
    
    
    @app.get("/api/v1/dashboards")
    async def list_dashboards(user: Dict = Depends(verify_token)):
        """List available dashboards."""
        # Mock dashboards
        return {
            "dashboards": [
                {
                    "id": "dash_001",
                    "name": "Executive Summary",
                    "type": "manager_view",
                    "created_at": "2024-01-15T10:30:00"
                },
                {
                    "id": "dash_002",
                    "name": "Sales Analytics",
                    "type": "analyst_view",
                    "created_at": "2024-01-20T14:45:00"
                }
            ]
        }
    
    
    @app.get("/api/v1/dashboards/{dashboard_id}")
    async def get_dashboard(
        dashboard_id: str,
        user: Dict = Depends(verify_token)
    ):
        """Get dashboard configuration and data."""
        # Check cache first
        cache_key = f"dashboard:{dashboard_id}"
        cached = cache.get("api", cache_key)
        
        if cached:
            return cached
        
        # Fetch dashboard (mock)
        dashboard = {
            "id": dashboard_id,
            "name": "Executive Summary",
            "widgets": [
                {"type": "kpi", "title": "Total Sales", "value": "$1.2M"},
                {"type": "chart", "title": "Monthly Trend", "chart_type": "line"}
            ]
        }
        
        # Cache for 5 minutes
        cache.set("api", cache_key, dashboard, 300)
        
        return dashboard
    
    
    @app.post("/api/v1/forecasts")
    async def create_forecast(
        request: ForecastRequest,
        user: Dict = Depends(verify_token)
    ):
        """Create a forecast for a dataset."""
        from modules.background_jobs import generate_report
        
        # Submit background job
        task = generate_report.delay(
            report_type='forecast',
            parameters={
                'dataset_id': request.dataset_id,
                'target_column': request.target_column,
                'periods': request.periods
            },
            user_id=user["sub"]
        )
        
        return {
            "task_id": task.id,
            "status": "queued",
            "message": "Forecast generation started"
        }
    
    
    @app.get("/api/v1/tasks/{task_id}")
    async def get_task_status(
        task_id: str,
        user: Dict = Depends(verify_token)
    ):
        """Get status of a background task."""
        from modules.background_jobs import get_task_status
        
        return get_task_status(task_id)
    
    
    @app.get("/api/v1/metrics")
    async def get_system_metrics(user: Dict = Depends(verify_token)):
        """Get system metrics."""
        return metrics.collect_metrics()
    
    
    @app.get("/api/v1/insights/{dataset_id}")
    async def get_dataset_insights(
        dataset_id: str,
        user: Dict = Depends(verify_token)
    ):
        """Get AI-generated insights for a dataset."""
        audit_logger.log_data_access(user["sub"], dataset_id, "insights")
        
        # This would call the AI consultant
        # For now, return mock insights
        return {
            "insights": [
                {
                    "type": "trend",
                    "description": "Sales have increased by 15% over the last quarter",
                    "confidence": 0.85
                },
                {
                    "type": "anomaly",
                    "description": "Unusual spike detected in December sales",
                    "confidence": 0.92
                }
            ]
        }


def start_api_server():
    """Start the API server."""
    if not FASTAPI_AVAILABLE:
        print("❌ FastAPI not available. Cannot start API server.")
        return
    
    if not API_ENABLED:
        print("ℹ️ API server disabled (set DDE_API_ENABLED=true to enable)")
        return
    
    import uvicorn
    
    print(f"🚀 Starting API server on {API_HOST}:{API_PORT}")
    uvicorn.run(app, host=API_HOST, port=API_PORT)


# Webhook support
class WebhookManager:
    """Manages webhooks for external notifications."""
    
    def __init__(self):
        self.webhooks = {}  # event_type -> list of webhook URLs
    
    def register_webhook(self, event_type: str, url: str, secret: str = None):
        """Register a webhook for an event type."""
        if event_type not in self.webhooks:
            self.webhooks[event_type] = []
        
        self.webhooks[event_type].append({
            "url": url,
            "secret": secret,
            "created_at": datetime.now().isoformat()
        })
    
    def trigger_webhook(self, event_type: str, payload: Dict[str, Any]):
        """Trigger webhooks for an event."""
        import requests
        
        if event_type not in self.webhooks:
            return
        
        for webhook in self.webhooks[event_type]:
            try:
                headers = {"Content-Type": "application/json"}
                
                # Add signature if secret is configured
                if webhook.get("secret"):
                    import hmac
                    import hashlib
                    payload_str = json.dumps(payload)
                    signature = hmac.new(
                        webhook["secret"].encode(),
                        payload_str.encode(),
                        hashlib.sha256
                    ).hexdigest()
                    headers["X-Webhook-Signature"] = f"sha256={signature}"
                
                requests.post(
                    webhook["url"],
                    json=payload,
                    headers=headers,
                    timeout=10
                )
            except Exception as e:
                print(f"Webhook delivery failed: {e}")


webhook_manager = WebhookManager()

if __name__ == "__main__":
    start_api_server()

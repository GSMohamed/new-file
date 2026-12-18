"""System metrics + health checks (port of monitoring.py, framework-free)."""
import os
from datetime import datetime

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


def system_metrics() -> dict:
    if not _HAS_PSUTIL:
        return {"available": False, "note": "Install psutil for system metrics."}
    root = os.path.abspath(os.sep)
    vm = psutil.virtual_memory()
    du = psutil.disk_usage(root)
    return {
        "available": True,
        "timestamp": datetime.utcnow().isoformat(),
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "memory": {"percent": vm.percent, "used_gb": round(vm.used / 1024**3, 2),
                   "available_gb": round(vm.available / 1024**3, 2)},
        "disk": {"percent": du.percent, "free_gb": round(du.free / 1024**3, 2)},
    }


def health_checks() -> dict:
    checks = {}

    # DB
    try:
        from sqlalchemy import text
        from app.db.session import engine
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        checks["database"] = False

    # Redis
    try:
        import redis
        from app.core.config import settings
        r = redis.from_url(settings.redis_url, socket_connect_timeout=2)
        r.ping()
        checks["redis"] = True
    except Exception:
        checks["redis"] = False

    # resources
    if _HAS_PSUTIL:
        checks["disk_space"] = psutil.disk_usage(os.path.abspath(os.sep)).percent < 90
        checks["memory"] = psutil.virtual_memory().percent < 95

    overall = "healthy" if all(checks.values()) else "degraded"
    return {"overall_status": overall, "checks": checks,
            "timestamp": datetime.utcnow().isoformat()}
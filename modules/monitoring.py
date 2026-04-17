"""
Monitoring & Health Checks Module
Provides system health monitoring and performance metrics
"""
import os
import time
import json
import psutil
import logging
from datetime import datetime
from typing import Dict, Any, List
from collections import deque

# Monitoring configuration
METRICS_ENABLED = os.environ.get("DDE_METRICS_ENABLED", "true").lower() == "true"
METRICS_RETENTION = int(os.environ.get("DDE_METRICS_RETENTION", "1000"))  # Number of data points to keep

# Ensure logs directory exists before configuring file handlers
os.makedirs('logs', exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/platform.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('dde_monitoring')

class SystemMetrics:
    """Collects and stores system performance metrics."""
    
    def __init__(self):
        self.cpu_history = deque(maxlen=METRICS_RETENTION)
        self.memory_history = deque(maxlen=METRICS_RETENTION)
        self.disk_history = deque(maxlen=METRICS_RETENTION)
        self.request_times = deque(maxlen=METRICS_RETENTION)
        self.error_count = 0
        self.last_update = None
    
    def collect_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics."""
        try:
            disk_root = os.path.abspath(os.sep)
            metrics = {
                "timestamp": datetime.now().isoformat(),
                "cpu_percent": psutil.cpu_percent(interval=0.2),
                "memory": {
                    "percent": psutil.virtual_memory().percent,
                    "used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
                    "available_gb": round(psutil.virtual_memory().available / (1024**3), 2)
                },
                "disk": {
                    "percent": psutil.disk_usage(disk_root).percent,
                    "used_gb": round(psutil.disk_usage(disk_root).used / (1024**3), 2),
                    "free_gb": round(psutil.disk_usage(disk_root).free / (1024**3), 2)
                },
                "network": {
                    "connections": len(psutil.net_connections(kind='inet'))
                }
            }
            
            # Store in history
            self.cpu_history.append(metrics["cpu_percent"])
            self.memory_history.append(metrics["memory"]["percent"])
            self.disk_history.append(metrics["disk"]["percent"])
            self.last_update = metrics["timestamp"]
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect metrics: {e}")
            return {"error": str(e)}
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of collected metrics."""
        if not self.cpu_history:
            return {"status": "no_data"}
        
        return {
            "status": "healthy" if self._is_healthy() else "warning",
            "cpu": {
                "current": self.cpu_history[-1] if self.cpu_history else 0,
                "avg_1h": sum(list(self.cpu_history)[-60:]) / min(60, len(self.cpu_history)) if self.cpu_history else 0,
                "peak": max(self.cpu_history) if self.cpu_history else 0
            },
            "memory": {
                "current": self.memory_history[-1] if self.memory_history else 0,
                "avg_1h": sum(list(self.memory_history)[-60:]) / min(60, len(self.memory_history)) if self.memory_history else 0
            },
            "disk": {
                "current": self.disk_history[-1] if self.disk_history else 0
            },
            "errors_last_hour": self.error_count
        }
    
    def _is_healthy(self) -> bool:
        """Check if system metrics are within healthy thresholds."""
        if not self.cpu_history or not self.memory_history:
            return True
        
        cpu_current = self.cpu_history[-1]
        memory_current = self.memory_history[-1]
        disk_current = self.disk_history[-1] if self.disk_history else 0
        
        # Thresholds: CPU < 80%, Memory < 85%, Disk < 90%
        return (cpu_current < 80 and memory_current < 85 and disk_current < 90)


class HealthChecker:
    """Performs health checks on various components."""
    
    def __init__(self):
        self.checks = {}
    
    def register_check(self, name: str, check_func):
        """Register a health check function."""
        self.checks[name] = check_func
    
    def run_all_checks(self) -> Dict[str, Any]:
        """Run all registered health checks."""
        results = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "healthy",
            "checks": {}
        }
        
        for name, check_func in self.checks.items():
            try:
                check_result = check_func()
                results["checks"][name] = {
                    "status": "pass" if check_result else "fail",
                    "healthy": check_result
                }
                if not check_result:
                    results["overall_status"] = "unhealthy"
            except Exception as e:
                results["checks"][name] = {
                    "status": "error",
                    "error": str(e)
                }
                results["overall_status"] = "unhealthy"
        
        return results
    
    def check_database(self) -> bool:
        """Check database connectivity."""
        try:
            from modules.database import test_connection
            success, _ = test_connection()
            return success
        except Exception:
            return False
    
    def check_cache(self) -> bool:
        """Check cache connectivity."""
        try:
            from modules.cache import cache
            # Try a simple operation
            cache.set("health_check", "test", "value", 60)
            result = cache.get("health_check", "test")
            return result == "value"
        except Exception:
            return False
    
    def check_disk_space(self) -> bool:
        """Check if disk space is sufficient."""
        try:
            disk = psutil.disk_usage(os.path.abspath(os.sep))
            # Alert if less than 10% free
            return disk.percent < 90
        except Exception:
            return False
    
    def check_memory(self) -> bool:
        """Check if memory is sufficient."""
        try:
            memory = psutil.virtual_memory()
            # Alert if more than 95% used
            return memory.percent < 95
        except Exception:
            return False


class AuditLogger:
    """Enhanced audit logging for security and compliance."""
    
    def __init__(self):
        self.audit_logger = logging.getLogger('dde_audit')
        
        # File handler for audit logs
        audit_handler = logging.FileHandler('logs/audit.jsonl')
        audit_handler.setFormatter(logging.Formatter('%(message)s'))
        self.audit_logger.addHandler(audit_handler)
        self.audit_logger.setLevel(logging.INFO)
    
    def log_event(self, event_type: str, user_id: str, details: Dict[str, Any]):
        """Log an audit event."""
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "details": details,
            "ip_address": details.get("ip_address", "unknown"),
            "user_agent": details.get("user_agent", "unknown")
        }
        
        self.audit_logger.info(json.dumps(event, default=str))
    
    def log_login(self, user_id: str, success: bool, ip_address: str = None):
        """Log login attempt."""
        self.log_event(
            "login_success" if success else "login_failure",
            user_id,
            {"ip_address": ip_address, "success": success}
        )
    
    def log_data_access(self, user_id: str, data_source: str, action: str):
        """Log data access."""
        self.log_event(
            "data_access",
            user_id,
            {"data_source": data_source, "action": action}
        )
    
    def log_security_event(self, event_type: str, user_id: str, description: str):
        """Log security-related events."""
        self.log_event(
            f"security_{event_type}",
            user_id,
            {"description": description}
        )


# Global instances
metrics = SystemMetrics()
health_checker = HealthChecker()
audit_logger = AuditLogger()

# Register default health checks
health_checker.register_check("database", health_checker.check_database)
health_checker.register_check("cache", health_checker.check_cache)
health_checker.register_check("disk_space", health_checker.check_disk_space)
health_checker.register_check("memory", health_checker.check_memory)

# Performance monitoring decorator
def monitor_performance(func_name: str):
    """Decorator to monitor function performance."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                # Log if execution time is concerning (> 5 seconds)
                if execution_time > 5:
                    logger.warning(f"Slow operation: {func_name} took {execution_time:.2f}s")
                
                metrics.request_times.append(execution_time)
                return result
            except Exception as e:
                metrics.error_count += 1
                logger.error(f"Error in {func_name}: {e}")
                raise
        
        return wrapper
    return decorator

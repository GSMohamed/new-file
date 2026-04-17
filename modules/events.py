"""
Webhook & Events System Module
Provides event-driven architecture for external integrations
"""
import os
import json
import hashlib
import hmac
import asyncio
import aiohttp
from typing import Dict, List, Optional, Callable, Any, Set
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import threading
import queue


class EventType(Enum):
    """Platform event types."""
    # Data Events
    DATA_UPLOADED = "data_uploaded"
    DATA_PROCESSED = "data_processed"
    DATA_CLEANED = "data_cleaned"
    DATA_DELETED = "data_deleted"
    
    # Analysis Events
    INSIGHT_GENERATED = "insight_generated"
    FORECAST_COMPLETED = "forecast_completed"
    ANOMALY_DETECTED = "anomaly_detected"
    CORRELATION_FOUND = "correlation_found"
    
    # User Events
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_REGISTERED = "user_registered"
    PASSWORD_CHANGED = "password_changed"
    
    # Dashboard Events
    DASHBOARD_CREATED = "dashboard_created"
    DASHBOARD_UPDATED = "dashboard_updated"
    DASHBOARD_SHARED = "dashboard_shared"
    REPORT_GENERATED = "report_generated"
    
    # System Events
    BACKUP_COMPLETED = "backup_completed"
    BACKUP_FAILED = "backup_failed"
    MAINTENANCE_MODE = "maintenance_mode"
    ERROR_OCCURRED = "error_occurred"
    
    # ML Events
    MODEL_TRAINED = "model_trained"
    PREDICTION_MADE = "prediction_made"
    TRAINING_COMPLETED = "training_completed"


@dataclass
class Event:
    """Event data structure."""
    type: EventType
    timestamp: datetime
    payload: Dict[str, Any]
    user_id: Optional[str] = None
    source: str = "platform"
    event_id: str = None
    
    def __post_init__(self):
        if self.event_id is None:
            self.event_id = self._generate_event_id()
    
    def _generate_event_id(self) -> str:
        """Generate unique event ID."""
        data = f"{self.type.value}:{self.timestamp.isoformat()}:{json.dumps(self.payload, sort_keys=True)}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "event_id": self.event_id,
            "type": self.type.value,
            "timestamp": self.timestamp.isoformat(),
            "payload": self.payload,
            "user_id": self.user_id,
            "source": self.source
        }
    
    def to_json(self) -> str:
        """Convert event to JSON string."""
        return json.dumps(self.to_dict(), default=str)


@dataclass
class WebhookSubscription:
    """Webhook subscription configuration."""
    id: str
    url: str
    events: Set[EventType]
    secret: Optional[str]
    is_active: bool = True
    created_at: datetime = None
    retry_count: int = 3
    timeout_seconds: int = 30
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if isinstance(self.events, list):
            self.events = set(self.events)
    
    def matches_event(self, event_type: EventType) -> bool:
        """Check if subscription matches event type."""
        return event_type in self.events or EventType.DATA_PROCESSED in self.events
    
    def generate_signature(self, payload: str) -> str:
        """Generate HMAC signature for webhook payload."""
        if not self.secret:
            return ""
        
        signature = hmac.new(
            self.secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return f"sha256={signature}"


class EventBus:
    """Central event bus for publishing and subscribing to events."""
    
    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._event_history: List[Event] = []
        self._max_history = 1000
        self._lock = threading.Lock()
    
    def subscribe(self, event_type: EventType, callback: Callable[[Event], None]):
        """Subscribe to an event type."""
        with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable[[Event], None]):
        """Unsubscribe from an event type."""
        with self._lock:
            if event_type in self._subscribers:
                self._subscribers[event_type] = [
                    cb for cb in self._subscribers[event_type] if cb != callback
                ]
    
    def publish(self, event: Event):
        """Publish an event to all subscribers."""
        # Store in history
        with self._lock:
            self._event_history.append(event)
            if len(self._event_history) > self._max_history:
                self._event_history.pop(0)
        
        # Notify subscribers
        callbacks = self._subscribers.get(event.type, [])
        
        # Also notify wildcard subscribers
        if EventType.DATA_PROCESSED in self._subscribers:
            callbacks.extend(self._subscribers[EventType.DATA_PROCESSED])
        
        for callback in callbacks:
            try:
                callback(event)
            except Exception as e:
                print(f"Error notifying subscriber: {e}")
    
    def get_event_history(self, event_type: Optional[EventType] = None,
                         limit: int = 100) -> List[Event]:
        """Get recent event history."""
        with self._lock:
            events = self._event_history
            
            if event_type:
                events = [e for e in events if e.type == event_type]
            
            return events[-limit:]
    
    def clear_history(self):
        """Clear event history."""
        with self._lock:
            self._event_history.clear()


class WebhookManager:
    """Manages webhook subscriptions and deliveries."""
    
    def __init__(self):
        self.subscriptions: Dict[str, WebhookSubscription] = {}
        self.delivery_history: List[Dict] = []
        self._delivery_queue: queue.Queue = queue.Queue()
        self._worker_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Subscribe to all events
        self._subscribe_to_events()
    
    def _subscribe_to_events(self):
        """Subscribe to all platform events."""
        for event_type in EventType:
            event_bus.subscribe(event_type, self._on_event)
    
    def _on_event(self, event: Event):
        """Handle incoming events."""
        # Queue webhook deliveries
        for sub in self.subscriptions.values():
            if sub.is_active and sub.matches_event(event.type):
                self._delivery_queue.put({
                    "subscription": sub,
                    "event": event
                })
    
    def start_worker(self):
        """Start the webhook delivery worker thread."""
        if self._running:
            return
        
        self._running = True
        self._worker_thread = threading.Thread(target=self._delivery_worker, daemon=True)
        self._worker_thread.start()
    
    def stop_worker(self):
        """Stop the webhook delivery worker."""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
    
    def _delivery_worker(self):
        """Worker thread for delivering webhooks."""
        while self._running:
            try:
                item = self._delivery_queue.get(timeout=1)
                self._deliver_webhook(item["subscription"], item["event"])
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Webhook delivery error: {e}")
    
    def _deliver_webhook(self, subscription: WebhookSubscription, event: Event):
        """Deliver webhook to subscriber."""
        import requests
        
        payload = event.to_json()
        headers = {
            "Content-Type": "application/json",
            "X-Event-Type": event.type.value,
            "X-Event-ID": event.event_id,
            "X-Delivery-Timestamp": datetime.now().isoformat()
        }
        
        # Add signature if secret is configured
        if subscription.secret:
            headers["X-Webhook-Signature"] = subscription.generate_signature(payload)
        
        # Attempt delivery with retries
        for attempt in range(subscription.retry_count):
            try:
                response = requests.post(
                    subscription.url,
                    data=payload,
                    headers=headers,
                    timeout=subscription.timeout_seconds
                )
                
                # Log delivery
                self.delivery_history.append({
                    "event_id": event.event_id,
                    "subscription_id": subscription.id,
                    "timestamp": datetime.now().isoformat(),
                    "status_code": response.status_code,
                    "success": 200 <= response.status_code < 300,
                    "attempt": attempt + 1
                })
                
                if 200 <= response.status_code < 300:
                    return True
                    
            except Exception as e:
                if attempt == subscription.retry_count - 1:
                    # Final attempt failed
                    self.delivery_history.append({
                        "event_id": event.event_id,
                        "subscription_id": subscription.id,
                        "timestamp": datetime.now().isoformat(),
                        "error": str(e),
                        "success": False,
                        "attempt": attempt + 1
                    })
        
        return False
    
    def register_webhook(self, url: str, events: List[EventType],
                        secret: Optional[str] = None,
                        subscription_id: Optional[str] = None) -> str:
        """Register a new webhook subscription."""
        import uuid
        
        sub_id = subscription_id or str(uuid.uuid4())
        
        subscription = WebhookSubscription(
            id=sub_id,
            url=url,
            events=set(events),
            secret=secret
        )
        
        self.subscriptions[sub_id] = subscription
        
        # Start worker if not running
        if not self._running:
            self.start_worker()
        
        return sub_id
    
    def unregister_webhook(self, subscription_id: str) -> bool:
        """Remove a webhook subscription."""
        if subscription_id in self.subscriptions:
            del self.subscriptions[subscription_id]
            return True
        return False
    
    def list_subscriptions(self) -> List[Dict[str, Any]]:
        """List all webhook subscriptions."""
        return [
            {
                "id": sub.id,
                "url": sub.url,
                "events": [e.value for e in sub.events],
                "is_active": sub.is_active,
                "created_at": sub.created_at.isoformat()
            }
            for sub in self.subscriptions.values()
        ]
    
    def get_delivery_stats(self, subscription_id: Optional[str] = None) -> Dict[str, Any]:
        """Get webhook delivery statistics."""
        history = self.delivery_history
        
        if subscription_id:
            history = [h for h in history if h.get("subscription_id") == subscription_id]
        
        total = len(history)
        successful = len([h for h in history if h.get("success")])
        failed = total - successful
        
        return {
            "total_deliveries": total,
            "successful": successful,
            "failed": failed,
            "success_rate": successful / total if total > 0 else 0,
            "recent_failures": [h for h in history if not h.get("success")][-10:]
        }
    
    def test_webhook(self, subscription_id: str) -> Dict[str, Any]:
        """Test a webhook with a sample event."""
        if subscription_id not in self.subscriptions:
            return {"error": "Subscription not found"}
        
        subscription = self.subscriptions[subscription_id]
        
        # Create test event
        test_event = Event(
            type=EventType.DATA_PROCESSED,
            timestamp=datetime.now(),
            payload={"test": True, "message": "Webhook test event"},
            source="webhook_test"
        )
        
        # Attempt delivery
        success = self._deliver_webhook(subscription, test_event)
        
        return {
            "subscription_id": subscription_id,
            "test_event_id": test_event.event_id,
            "success": success,
            "url": subscription.url
        }


class EventTrigger:
    """Define event-driven triggers for automated actions."""
    
    def __init__(self):
        self.triggers: Dict[str, Dict] = {}
        self._subscribe_to_events()
    
    def _subscribe_to_events(self):
        """Subscribe to events for trigger evaluation."""
        event_bus.subscribe(EventType.ANOMALY_DETECTED, self._on_anomaly)
        event_bus.subscribe(EventType.ERROR_OCCURRED, self._on_error)
    
    def _on_anomaly(self, event: Event):
        """Handle anomaly detection events."""
        # Check if any triggers match
        for trigger_id, trigger in self.triggers.items():
            if trigger["event_type"] == EventType.ANOMALY_DETECTED:
                if self._evaluate_condition(trigger["condition"], event.payload):
                    self._execute_action(trigger["action"], event)
    
    def _on_error(self, event: Event):
        """Handle error events."""
        # Could trigger alerts, notifications, etc.
        pass
    
    def _evaluate_condition(self, condition: Dict, payload: Dict) -> bool:
        """Evaluate trigger condition."""
        # Simple condition evaluation
        if not condition:
            return True
        
        for key, expected_value in condition.items():
            actual_value = payload.get(key)
            if actual_value != expected_value:
                return False
        
        return True
    
    def _execute_action(self, action: Dict, event: Event):
        """Execute trigger action."""
        action_type = action.get("type")
        
        if action_type == "email":
            self._send_email(action, event)
        elif action_type == "webhook":
            self._call_webhook(action, event)
        elif action_type == "notification":
            self._send_notification(action, event)
        elif action_type == "report":
            self._generate_report(action, event)
    
    def create_trigger(self, name: str, event_type: EventType,
                      condition: Optional[Dict], action: Dict) -> str:
        """Create a new event trigger."""
        import uuid
        
        trigger_id = str(uuid.uuid4())
        
        self.triggers[trigger_id] = {
            "id": trigger_id,
            "name": name,
            "event_type": event_type,
            "condition": condition or {},
            "action": action,
            "created_at": datetime.now(),
            "enabled": True
        }
        
        return trigger_id
    
    def list_triggers(self) -> List[Dict]:
        """List all triggers."""
        return [
            {
                "id": t["id"],
                "name": t["name"],
                "event_type": t["event_type"].value,
                "enabled": t["enabled"]
            }
            for t in self.triggers.values()
        ]
    
    def _send_email(self, action: Dict, event: Event):
        """Send email notification (placeholder)."""
        print(f"Sending email to {action.get('to')}: {event.type.value}")
    
    def _call_webhook(self, action: Dict, event: Event):
        """Call external webhook (placeholder)."""
        print(f"Calling webhook {action.get('url')}: {event.type.value}")
    
    def _send_notification(self, action: Dict, event: Event):
        """Send in-app notification (placeholder)."""
        print(f"Notification: {action.get('message', event.type.value)}")
    
    def _generate_report(self, action: Dict, event: Event):
        """Generate report (placeholder)."""
        print(f"Generating report: {action.get('template')}")


# Helper functions for publishing events
def publish_data_uploaded(user_id: str, dataset_id: str, filename: str, rows: int):
    """Publish data uploaded event."""
    event = Event(
        type=EventType.DATA_UPLOADED,
        timestamp=datetime.now(),
        payload={
            "dataset_id": dataset_id,
            "filename": filename,
            "rows": rows
        },
        user_id=user_id
    )
    event_bus.publish(event)


def publish_insight_generated(user_id: str, insight_type: str, summary: str):
    """Publish insight generated event."""
    event = Event(
        type=EventType.INSIGHT_GENERATED,
        timestamp=datetime.now(),
        payload={
            "insight_type": insight_type,
            "summary": summary
        },
        user_id=user_id
    )
    event_bus.publish(event)


def publish_anomaly_detected(user_id: str, anomaly_type: str, 
                            severity: str, details: Dict):
    """Publish anomaly detected event."""
    event = Event(
        type=EventType.ANOMALY_DETECTED,
        timestamp=datetime.now(),
        payload={
            "anomaly_type": anomaly_type,
            "severity": severity,
            "details": details
        },
        user_id=user_id
    )
    event_bus.publish(event)


def publish_forecast_completed(user_id: str, forecast_id: str, 
                              accuracy: float, periods: int):
    """Publish forecast completed event."""
    event = Event(
        type=EventType.FORECAST_COMPLETED,
        timestamp=datetime.now(),
        payload={
            "forecast_id": forecast_id,
            "accuracy": accuracy,
            "periods": periods
        },
        user_id=user_id
    )
    event_bus.publish(event)


def publish_model_trained(user_id: str, model_name: str, 
                         accuracy: float, dataset_id: str):
    """Publish model trained event."""
    event = Event(
        type=EventType.MODEL_TRAINED,
        timestamp=datetime.now(),
        payload={
            "model_name": model_name,
            "accuracy": accuracy,
            "dataset_id": dataset_id
        },
        user_id=user_id
    )
    event_bus.publish(event)


# Global instances
event_bus = EventBus()
webhook_manager = WebhookManager()
event_trigger = EventTrigger()

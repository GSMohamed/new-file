"""
Real-time Streaming Data Module
Provides Kafka integration, WebSocket support, and stream processing
"""
import os
import json
import asyncio
import threading
from typing import Dict, List, Optional, Callable, Any, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque
import queue
import time


@dataclass
class StreamMessage:
    """Stream message structure."""
    topic: str
    key: str
    value: Dict[str, Any]
    timestamp: datetime
    partition: int = 0
    offset: int = 0


class KafkaConsumer:
    """Kafka consumer for real-time data streaming."""
    
    def __init__(self, bootstrap_servers: str = 'localhost:9092',
                 group_id: str = 'dde_consumer_group',
                 auto_offset_reset: str = 'latest'):
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.auto_offset_reset = auto_offset_reset
        self.consumer = None
        self.running = False
        self.callbacks: Dict[str, List[Callable]] = {}
        self._thread: Optional[threading.Thread] = None
        self.message_buffer: deque = deque(maxlen=10000)
        self.stats = {
            'messages_received': 0,
            'messages_processed': 0,
            'errors': 0,
            'start_time': None
        }
    
    def _create_consumer(self, topics: List[str]):
        """Create Kafka consumer."""
        try:
            from kafka import KafkaConsumer as KConsumer
            
            self.consumer = KConsumer(
                *topics,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                auto_offset_reset=self.auto_offset_reset,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                enable_auto_commit=True,
                auto_commit_interval_ms=5000
            )
            return True
        except ImportError:
            print("kafka-python not installed. Install with: pip install kafka-python")
            return False
        except Exception as e:
            print(f"Failed to create Kafka consumer: {e}")
            return False
    
    def subscribe(self, topic: str, callback: Callable[[StreamMessage], None]):
        """Subscribe to a topic with callback."""
        if topic not in self.callbacks:
            self.callbacks[topic] = []
        self.callbacks[topic].append(callback)
    
    def start(self, topics: List[str]):
        """Start consuming messages."""
        if not self._create_consumer(topics):
            return False
        
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        self._thread = threading.Thread(target=self._consume_loop, daemon=True)
        self._thread.start()
        
        return True
    
    def _consume_loop(self):
        """Main consumption loop."""
        try:
            for message in self.consumer:
                if not self.running:
                    break
                
                try:
                    stream_msg = StreamMessage(
                        topic=message.topic,
                        key=message.key.decode('utf-8') if message.key else '',
                        value=message.value,
                        timestamp=datetime.fromtimestamp(message.timestamp / 1000),
                        partition=message.partition,
                        offset=message.offset
                    )
                    
                    # Buffer message
                    self.message_buffer.append(stream_msg)
                    self.stats['messages_received'] += 1
                    
                    # Notify callbacks
                    if message.topic in self.callbacks:
                        for callback in self.callbacks[message.topic]:
                            try:
                                callback(stream_msg)
                                self.stats['messages_processed'] += 1
                            except Exception as e:
                                self.stats['errors'] += 1
                                print(f"Callback error: {e}")
                
                except Exception as e:
                    self.stats['errors'] += 1
                    print(f"Message processing error: {e}")
                    
        except Exception as e:
            print(f"Consumer loop error: {e}")
        finally:
            if self.consumer:
                self.consumer.close()
    
    def stop(self):
        """Stop consuming."""
        self.running = False
        if self._thread:
            self._thread.join(timeout=5)
    
    def get_buffered_messages(self, n: int = 100) -> List[StreamMessage]:
        """Get recent messages from buffer."""
        return list(self.message_buffer)[-n:]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get consumer statistics."""
        stats = self.stats.copy()
        if stats['start_time']:
            runtime = (datetime.now() - stats['start_time']).total_seconds()
            stats['runtime_seconds'] = runtime
            stats['messages_per_second'] = stats['messages_received'] / max(runtime, 1)
        return stats


class KafkaProducer:
    """Kafka producer for publishing events."""
    
    def __init__(self, bootstrap_servers: str = 'localhost:9092'):
        self.bootstrap_servers = bootstrap_servers
        self.producer = None
        self._connect()
    
    def _connect(self):
        """Connect to Kafka."""
        try:
            from kafka import KafkaProducer as KProducer
            
            self.producer = KProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3
            )
        except Exception as e:
            print(f"Failed to create Kafka producer: {e}")
    
    def send(self, topic: str, value: Dict[str, Any], key: Optional[str] = None):
        """Send message to topic."""
        if not self.producer:
            return False
        
        try:
            future = self.producer.send(topic, value=value, key=key)
            # Wait for send (optional)
            # record_metadata = future.get(timeout=10)
            return True
        except Exception as e:
            print(f"Failed to send message: {e}")
            return False
    
    def flush(self):
        """Flush pending messages."""
        if self.producer:
            self.producer.flush()
    
    def close(self):
        """Close producer."""
        if self.producer:
            self.producer.close()


class WebSocketServer:
    """WebSocket server for real-time dashboard updates."""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 8765):
        self.host = host
        self.port = port
        self.clients: set = set()
        self.running = False
        self.server = None
        self.message_queue: queue.Queue = queue.Queue()
        self._thread: Optional[threading.Thread] = None
    
    async def _handle_client(self, websocket, path):
        """Handle WebSocket client connection."""
        self.clients.add(websocket)
        print(f"Client connected. Total clients: {len(self.clients)}")
        
        try:
            async for message in websocket:
                # Handle incoming messages if needed
                data = json.loads(message)
                print(f"Received: {data}")
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            self.clients.discard(websocket)
            print(f"Client disconnected. Total clients: {len(self.clients)}")
    
    def _run_server(self):
        """Run WebSocket server."""
        try:
            import websockets
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            self.server = websockets.serve(
                self._handle_client, 
                self.host, 
                self.port
            )
            
            loop.run_until_complete(self.server)
            loop.run_forever()
            
        except ImportError:
            print("websockets not installed. Install with: pip install websockets")
        except Exception as e:
            print(f"WebSocket server error: {e}")
    
    def start(self):
        """Start WebSocket server."""
        self.running = True
        self._thread = threading.Thread(target=self._run_server, daemon=True)
        self._thread.start()
        print(f"WebSocket server started on ws://{self.host}:{self.port}")
    
    def stop(self):
        """Stop WebSocket server."""
        self.running = False
        if self.server:
            self.server.close()
    
    def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients."""
        if not self.clients:
            return
        
        async def _broadcast():
            import websockets
            
            message_json = json.dumps(message)
            disconnected = set()
            
            for client in self.clients:
                try:
                    await client.send(message_json)
                except:
                    disconnected.add(client)
            
            # Remove disconnected clients
            self.clients -= disconnected
        
        # Run broadcast in event loop
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(_broadcast())
            else:
                loop.run_until_complete(_broadcast())
        except:
            pass
    
    def get_client_count(self) -> int:
        """Get number of connected clients."""
        return len(self.clients)


class StreamProcessor:
    """Process streaming data with windowing and aggregations."""
    
    def __init__(self, window_size: int = 100, window_time: int = 60):
        """
        Initialize stream processor.
        
        Args:
            window_size: Number of messages in window
            window_time: Window time in seconds
        """
        self.window_size = window_size
        self.window_time = window_time
        self.windows: Dict[str, deque] = {}
        self.aggregations: Dict[str, Dict] = {}
        self.callbacks: List[Callable] = []
    
    def process_message(self, message: StreamMessage):
        """Process a stream message."""
        topic = message.topic
        
        # Initialize window for topic
        if topic not in self.windows:
            self.windows[topic] = deque(maxlen=self.window_size)
        
        # Add to window
        self.windows[topic].append(message)
        
        # Check if window is ready for processing
        if len(self.windows[topic]) >= self.window_size:
            self._process_window(topic)
    
    def _process_window(self, topic: str):
        """Process a full window of messages."""
        window = list(self.windows[topic])
        
        # Calculate aggregations
        agg = self._calculate_aggregations(window)
        self.aggregations[topic] = agg
        
        # Notify callbacks
        for callback in self.callbacks:
            try:
                callback(topic, agg, window)
            except Exception as e:
                print(f"Callback error: {e}")
        
        # Clear window
        self.windows[topic].clear()
    
    def _calculate_aggregations(self, window: List[StreamMessage]) -> Dict[str, Any]:
        """Calculate aggregations for a window."""
        if not window:
            return {}
        
        # Extract numeric values
        values = []
        for msg in window:
            if isinstance(msg.value, dict):
                for v in msg.value.values():
                    if isinstance(v, (int, float)):
                        values.append(v)
        
        if not values:
            return {'count': len(window)}
        
        import numpy as np
        
        return {
            'count': len(window),
            'sum': np.sum(values),
            'mean': np.mean(values),
            'std': np.std(values),
            'min': np.min(values),
            'max': np.max(values),
            'timestamp': datetime.now().isoformat()
        }
    
    def on_window_full(self, callback: Callable[[str, Dict, List], None]):
        """Register callback for when window is full."""
        self.callbacks.append(callback)
    
    def get_current_aggregations(self, topic: str) -> Optional[Dict]:
        """Get current aggregations for a topic."""
        return self.aggregations.get(topic)


class RealTimeDashboardUpdater:
    """Update dashboards in real-time with streaming data."""
    
    def __init__(self, websocket_server: WebSocketServer):
        self.ws_server = websocket_server
        self.kafka_consumer = KafkaConsumer()
        self.stream_processor = StreamProcessor()
        self._setup_pipeline()
    
    def _setup_pipeline(self):
        """Setup data processing pipeline."""
        # Connect stream processor to WebSocket
        self.stream_processor.on_window_full(
            lambda topic, agg, window: self._broadcast_update(topic, agg)
        )
        
        # Connect Kafka to stream processor
        self.kafka_consumer.subscribe('#', self.stream_processor.process_message)
    
    def _broadcast_update(self, topic: str, aggregation: Dict):
        """Broadcast update to all connected clients."""
        message = {
            'type': 'dashboard_update',
            'topic': topic,
            'data': aggregation,
            'timestamp': datetime.now().isoformat()
        }
        
        self.ws_server.broadcast(message)
    
    def start(self, kafka_topics: List[str]):
        """Start real-time updates."""
        self.ws_server.start()
        self.kafka_consumer.start(kafka_topics)
    
    def stop(self):
        """Stop real-time updates."""
        self.kafka_consumer.stop()
        self.ws_server.stop()


class StreamAlertManager:
    """Manage alerts based on streaming data."""
    
    def __init__(self):
        self.rules: List[Dict] = []
        self.alert_history: deque = deque(maxlen=1000)
        self.kafka_producer = None
    
    def add_threshold_rule(self, topic: str, field: str, 
                          operator: str, value: float,
                          alert_name: str, severity: str = 'warning'):
        """
        Add threshold-based alert rule.
        
        Args:
            topic: Kafka topic to monitor
            field: Field to check
            operator: 'gt', 'lt', 'eq', 'gte', 'lte'
            value: Threshold value
            alert_name: Name of the alert
            severity: 'info', 'warning', 'critical'
        """
        self.rules.append({
            'type': 'threshold',
            'topic': topic,
            'field': field,
            'operator': operator,
            'value': value,
            'alert_name': alert_name,
            'severity': severity,
            'created_at': datetime.now()
        })
    
    def add_anomaly_rule(self, topic: str, field: str,
                        alert_name: str, sensitivity: float = 2.0):
        """Add anomaly detection rule."""
        self.rules.append({
            'type': 'anomaly',
            'topic': topic,
            'field': field,
            'alert_name': alert_name,
            'sensitivity': sensitivity,
            'history': deque(maxlen=100),
            'created_at': datetime.now()
        })
    
    def check_message(self, message: StreamMessage):
        """Check message against all rules."""
        for rule in self.rules:
            if rule['topic'] != message.topic:
                continue
            
            if rule['type'] == 'threshold':
                self._check_threshold_rule(rule, message)
            elif rule['type'] == 'anomaly':
                self._check_anomaly_rule(rule, message)
    
    def _check_threshold_rule(self, rule: Dict, message: StreamMessage):
        """Check threshold rule."""
        field = rule['field']
        value = message.value.get(field)
        
        if value is None:
            return
        
        threshold = rule['value']
        operator = rule['operator']
        
        triggered = False
        if operator == 'gt' and value > threshold:
            triggered = True
        elif operator == 'lt' and value < threshold:
            triggered = True
        elif operator == 'eq' and value == threshold:
            triggered = True
        elif operator == 'gte' and value >= threshold:
            triggered = True
        elif operator == 'lte' and value <= threshold:
            triggered = True
        
        if triggered:
            self._trigger_alert(rule, message, {'threshold': threshold, 'actual': value})
    
    def _check_anomaly_rule(self, rule: Dict, message: StreamMessage):
        """Check anomaly detection rule."""
        field = rule['field']
        value = message.value.get(field)
        
        if value is None:
            return
        
        history = rule['history']
        history.append(value)
        
        if len(history) < 10:
            return
        
        import numpy as np
        
        mean = np.mean(history)
        std = np.std(history)
        
        if std == 0:
            return
        
        z_score = abs(value - mean) / std
        
        if z_score > rule['sensitivity']:
            self._trigger_alert(rule, message, {'z_score': z_score, 'mean': mean, 'std': std})
    
    def _trigger_alert(self, rule: Dict, message: StreamMessage, details: Dict):
        """Trigger an alert."""
        alert = {
            'alert_name': rule['alert_name'],
            'severity': rule['severity'],
            'topic': message.topic,
            'timestamp': datetime.now().isoformat(),
            'message_value': message.value,
            'details': details,
            'rule_type': rule['type']
        }
        
        self.alert_history.append(alert)
        
        # Send to alerts topic
        if self.kafka_producer:
            self.kafka_producer.send('alerts', alert)
        
        print(f"ALERT [{rule['severity'].upper()}]: {rule['alert_name']}")
    
    def get_active_alerts(self, severity: Optional[str] = None) -> List[Dict]:
        """Get active alerts."""
        alerts = list(self.alert_history)
        
        if severity:
            alerts = [a for a in alerts if a['severity'] == severity]
        
        return alerts[-100:]  # Last 100 alerts


class StreamMetricsCollector:
    """Collect and expose metrics for streaming data."""
    
    def __init__(self):
        self.metrics: Dict[str, Any] = {
            'messages_per_second': deque(maxlen=60),
            'latency_ms': deque(maxlen=1000),
            'error_rate': deque(maxlen=60),
            'throughput_bytes': deque(maxlen=60)
        }
        self.start_time = datetime.now()
    
    def record_message(self, message_size: int, processing_time_ms: float):
        """Record message metrics."""
        self.metrics['latency_ms'].append(processing_time_ms)
        self.metrics['throughput_bytes'].append(message_size)
    
    def record_error(self):
        """Record error occurrence."""
        self.metrics['error_rate'].append(1)
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        import numpy as np
        
        latency_list = list(self.metrics['latency_ms'])
        throughput_list = list(self.metrics['throughput_bytes'])
        
        return {
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
            'avg_latency_ms': np.mean(latency_list) if latency_list else 0,
            'p99_latency_ms': np.percentile(latency_list, 99) if latency_list else 0,
            'avg_throughput_bps': np.mean(throughput_list) if throughput_list else 0,
            'total_messages': len(latency_list),
            'error_count': len(self.metrics['error_rate'])
        }


# Global instances (initialized on demand)
_streaming_instances = {}

def get_kafka_consumer(bootstrap_servers: str = 'localhost:9092') -> KafkaConsumer:
    """Get or create Kafka consumer instance."""
    key = f'consumer_{bootstrap_servers}'
    if key not in _streaming_instances:
        _streaming_instances[key] = KafkaConsumer(bootstrap_servers=bootstrap_servers)
    return _streaming_instances[key]

def get_kafka_producer(bootstrap_servers: str = 'localhost:9092') -> KafkaProducer:
    """Get or create Kafka producer instance."""
    key = f'producer_{bootstrap_servers}'
    if key not in _streaming_instances:
        _streaming_instances[key] = KafkaProducer(bootstrap_servers=bootstrap_servers)
    return _streaming_instances[key]

def get_websocket_server(host: str = '0.0.0.0', port: int = 8765) -> WebSocketServer:
    """Get or create WebSocket server instance."""
    key = f'ws_{host}_{port}'
    if key not in _streaming_instances:
        _streaming_instances[key] = WebSocketServer(host=host, port=port)
    return _streaming_instances[key]

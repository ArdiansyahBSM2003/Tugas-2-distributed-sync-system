import asyncio
import json
import time
import logging
from typing import Dict, List, Optional
from collections import deque
from src.nodes.base_node import BaseNode
from aiohttp import web

logger = logging.getLogger(__name__)

# Make Redis optional for development
try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("redis package not available, using in-memory only")

class QueueMessage:
    def __init__(self, message_id: str, data: Dict, timestamp: float):
        self.message_id = message_id
        self.data = data
        self.timestamp = timestamp
        self.retry_count = 0

class QueueNode(BaseNode):
    """Distributed Queue with at-least-once delivery"""
    
    def __init__(self, node_id: str, host: str, port: int, peers: list, redis_url: str = "redis://localhost"):
        super().__init__(node_id, host, port, peers)
        self.queues: Dict[str, deque] = {}
        self.in_flight: Dict[str, QueueMessage] = {}
        self.redis_url = redis_url
        self.redis_client: Optional[object] = None
        self.redis_enabled = False
        
    async def start(self):
        """Start queue node with optional Redis persistence"""
        await super().start()
        
        if REDIS_AVAILABLE:
            try:
                self.redis_client = await redis.from_url(self.redis_url)
                await self.redis_client.ping()
                await self._recover_from_redis()
                self.redis_enabled = True
                logger.info("Connected to Redis for persistence")
            except Exception as e:
                logger.warning(f"Redis not available, using in-memory only: {e}")
                self.redis_enabled = False
        else:
            logger.info("Using in-memory queue (Redis not installed)")
            
    def setup_routes(self):
        """Setup queue-specific routes"""
        super().setup_routes()
        self.app.router.add_post('/queue/{queue_name}/push', self.push_message)
        self.app.router.add_post('/queue/{queue_name}/pop', self.pop_message)
        self.app.router.add_post('/queue/{queue_name}/ack', self.ack_message)
        self.app.router.add_get('/queue/{queue_name}/size', self.queue_size)
        
    async def push_message(self, request):
        """Push message to queue"""
        start_time = time.time()
        
        try:
            queue_name = request.match_info['queue_name']
            data = await request.json()
            
            message_id = f"{self.node_id}_{time.time()}_{id(data)}"
            message = QueueMessage(message_id, data, time.time())
            
            # Add to queue
            if queue_name not in self.queues:
                self.queues[queue_name] = deque()
            self.queues[queue_name].append(message)
            
            # Persist to Redis if available
            if self.redis_enabled and self.redis_client:
                await self._persist_message(queue_name, message)
                
            self.metrics.increment_counter('messages_pushed')
            latency = (time.time() - start_time) * 1000
            self.metrics.record_latency('queue_push', latency)
            
            return web.json_response({
                "success": True,
                "message_id": message_id,
                "queue_size": len(self.queues[queue_name]),
                "redis_enabled": self.redis_enabled
            })
            
        except Exception as e:
            logger.error(f"Error pushing message: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def pop_message(self, request):
        """Pop message from queue"""
        start_time = time.time()
        
        try:
            queue_name = request.match_info['queue_name']
            
            if queue_name not in self.queues or not self.queues[queue_name]:
                return web.json_response({
                    "success": False,
                    "error": "Queue empty"
                }, status=404)
                
            # Get message
            message = self.queues[queue_name].popleft()
            self.in_flight[message.message_id] = message
            
            self.metrics.increment_counter('messages_popped')
            latency = (time.time() - start_time) * 1000
            self.metrics.record_latency('queue_pop', latency)
            
            return web.json_response({
                "success": True,
                "message_id": message.message_id,
                "data": message.data,
                "timestamp": message.timestamp
            })
            
        except Exception as e:
            logger.error(f"Error popping message: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def ack_message(self, request):
        """Acknowledge message processing"""
        try:
            queue_name = request.match_info['queue_name']
            data = await request.json()
            message_id = data.get('message_id')
            
            if message_id in self.in_flight:
                del self.in_flight[message_id]
                
                # Remove from Redis if available
                if self.redis_enabled and self.redis_client:
                    try:
                        await self.redis_client.hdel(f"queue:{queue_name}", message_id)
                    except Exception as e:
                        logger.warning(f"Failed to delete from Redis: {e}")
                    
                self.metrics.increment_counter('messages_acked')
                
                return web.json_response({
                    "success": True,
                    "message_id": message_id
                })
            else:
                return web.json_response({
                    "success": False,
                    "error": "Message not found"
                }, status=404)
                
        except Exception as e:
            logger.error(f"Error acknowledging message: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def queue_size(self, request):
        """Get queue size"""
        queue_name = request.match_info['queue_name']
        size = len(self.queues.get(queue_name, []))
        
        return web.json_response({
            "queue_name": queue_name,
            "size": size,
            "in_flight": len(self.in_flight),
            "redis_enabled": self.redis_enabled
        })
        
    async def _persist_message(self, queue_name: str, message: QueueMessage):
        """Persist message to Redis"""
        if self.redis_client:
            try:
                await self.redis_client.hset(
                    f"queue:{queue_name}",
                    message.message_id,
                    json.dumps({
                        "data": message.data,
                        "timestamp": message.timestamp
                    })
                )
            except Exception as e:
                logger.error(f"Error persisting message: {e}")
                
    async def _recover_from_redis(self):
        """Recover queues from Redis"""
        if self.redis_client:
            try:
                keys = await self.redis_client.keys("queue:*")
                for key in keys:
                    queue_name = key.decode().split(":")[1]
                    messages = await self.redis_client.hgetall(key)
                    
                    if queue_name not in self.queues:
                        self.queues[queue_name] = deque()
                        
                    for msg_id, msg_data in messages.items():
                        data = json.loads(msg_data)
                        message = QueueMessage(
                            msg_id.decode(),
                            data['data'],
                            data['timestamp']
                        )
                        self.queues[queue_name].append(message)
                        
                logger.info(f"Recovered {len(keys)} queues from Redis")
            except Exception as e:
                logger.error(f"Error recovering from Redis: {e}")

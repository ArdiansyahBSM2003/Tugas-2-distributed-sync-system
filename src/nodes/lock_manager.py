import asyncio
import time
import logging
from typing import Dict, Set
from aiohttp import web

from src.nodes.base_node import BaseNode
from src.communication.message_passing import Message, MessageType

logger = logging.getLogger(__name__)

class LockType:
    SHARED = "shared"
    EXCLUSIVE = "exclusive"

class Lock:
    def __init__(self, resource_id: str, lock_type: str, holder: str):
        self.resource_id = resource_id
        self.lock_type = lock_type
        self.holders: Set[str] = {holder}
        self.timestamp = time.time()
        self.ttl = 30  # seconds

class LockManager(BaseNode):
    """Distributed Lock Manager with deadlock detection"""
    
    def __init__(self, node_id: str, host: str, port: int, peers: list):
        super().__init__(node_id, host, port, peers)
        self.locks: Dict[str, Lock] = {}
        self.wait_graph: Dict[str, Set[str]] = {}  # For deadlock detection
        
    def setup_routes(self):
        """Setup lock-specific routes"""
        super().setup_routes()
        self.app.router.add_post('/lock/acquire', self.acquire_lock)
        self.app.router.add_post('/lock/release', self.release_lock)
        self.app.router.add_get('/lock/status/{resource_id}', self.lock_status)
        
    async def acquire_lock(self, request):
        """Acquire a lock on a resource"""
        start_time = time.time()
        
        try:
            data = await request.json()
            resource_id = data.get('resource_id')
            lock_type = data.get('lock_type', LockType.EXCLUSIVE)
            requester = data.get('requester', 'unknown')
            
            # Only leader can grant locks
            if not self.raft.is_leader():
                return web.json_response({
                    "success": False,
                    "error": "Not leader",
                    "leader": self.raft.get_leader_id()
                }, status=403)
                
            # Check if lock can be acquired
            if resource_id not in self.locks:
                # Grant new lock
                self.locks[resource_id] = Lock(resource_id, lock_type, requester)
                self.metrics.increment_counter('locks_acquired')
                
                latency = (time.time() - start_time) * 1000
                self.metrics.record_latency('lock_acquire', latency)
                
                return web.json_response({
                    "success": True,
                    "resource_id": resource_id,
                    "lock_type": lock_type
                })
                
            lock = self.locks[resource_id]
            
            # Check compatibility
            if lock_type == LockType.SHARED and lock.lock_type == LockType.SHARED:
                lock.holders.add(requester)
                self.metrics.increment_counter('locks_acquired')
                
                latency = (time.time() - start_time) * 1000
                self.metrics.record_latency('lock_acquire', latency)
                
                return web.json_response({
                    "success": True,
                    "resource_id": resource_id,
                    "lock_type": lock_type
                })
            else:
                # Lock conflict - check for deadlock
                if self._detect_deadlock(requester, list(lock.holders)):
                    return web.json_response({
                        "success": False,
                        "error": "Deadlock detected"
                    }, status=409)
                    
                return web.json_response({
                    "success": False,
                    "error": "Lock conflict",
                    "holders": list(lock.holders)
                }, status=409)
                
        except Exception as e:
            logger.error(f"Error acquiring lock: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def release_lock(self, request):
        """Release a lock"""
        try:
            data = await request.json()
            resource_id = data.get('resource_id')
            requester = data.get('requester', 'unknown')
            
            if not self.raft.is_leader():
                return web.json_response({
                    "success": False,
                    "error": "Not leader"
                }, status=403)
                
            if resource_id in self.locks:
                lock = self.locks[resource_id]
                lock.holders.discard(requester)
                
                if not lock.holders:
                    del self.locks[resource_id]
                    
                self.metrics.increment_counter('locks_released')
                
                return web.json_response({
                    "success": True,
                    "resource_id": resource_id
                })
            else:
                return web.json_response({
                    "success": False,
                    "error": "Lock not found"
                }, status=404)
                
        except Exception as e:
            logger.error(f"Error releasing lock: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def lock_status(self, request):
        """Get lock status"""
        resource_id = request.match_info['resource_id']
        
        if resource_id in self.locks:
            lock = self.locks[resource_id]
            return web.json_response({
                "locked": True,
                "lock_type": lock.lock_type,
                "holders": list(lock.holders),
                "age": time.time() - lock.timestamp
            })
        else:
            return web.json_response({
                "locked": False
            })
            
    def _detect_deadlock(self, requester: str, holders: list) -> bool:
        """Simple deadlock detection using wait-for graph"""
        # Build wait-for relationships
        for holder in holders:
            if requester not in self.wait_graph:
                self.wait_graph[requester] = set()
            self.wait_graph[requester].add(holder)
            
        # Check for cycles using DFS
        visited = set()
        rec_stack = set()
        
        def has_cycle(node):
            visited.add(node)
            rec_stack.add(node)
            
            if node in self.wait_graph:
                for neighbor in self.wait_graph[node]:
                    if neighbor not in visited:
                        if has_cycle(neighbor):
                            return True
                    elif neighbor in rec_stack:
                        return True
                        
            rec_stack.remove(node)
            return False
            
        return has_cycle(requester)
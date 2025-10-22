import asyncio
import time
import logging
from typing import Dict, Optional, Any
from collections import OrderedDict
from src.nodes.base_node import BaseNode
from aiohttp import web
from src.communication.message_passing import Message, MessageType

logger = logging.getLogger(__name__)

class CacheEntry:
    def __init__(self, key: str, value: Any, version: int):
        self.key = key
        self.value = value
        self.version = version
        self.timestamp = time.time()
        self.state = "Modified"  # MESI states: Modified, Exclusive, Shared, Invalid

class CacheNode(BaseNode):
    """Distributed Cache with MESI coherence protocol"""
    
    def __init__(self, node_id: str, host: str, port: int, peers: list, max_size: int = 1000):
        super().__init__(node_id, host, port, peers)
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.max_size = max_size
        self.version_tracker: Dict[str, int] = {}
        
    def setup_routes(self):
        """Setup cache-specific routes"""
        super().setup_routes()
        self.app.router.add_get('/cache/{key}', self.get_cache)
        self.app.router.add_post('/cache/{key}', self.set_cache)
        self.app.router.add_delete('/cache/{key}', self.delete_cache)
        self.app.router.add_post('/cache/invalidate', self.handle_invalidate)
        
    async def get_cache(self, request):
        """Get value from cache"""
        start_time = time.time()
        
        try:
            key = request.match_info['key']
            
            if key in self.cache:
                entry = self.cache[key]
                
                # Move to end (LRU)
                self.cache.move_to_end(key)
                
                # Update state to Shared if others might have it
                if entry.state == "Exclusive":
                    entry.state = "Shared"
                    
                self.metrics.increment_counter('cache_hits')
                latency = (time.time() - start_time) * 1000
                self.metrics.record_latency('cache_get', latency)
                
                return web.json_response({
                    "success": True,
                    "key": key,
                    "value": entry.value,
                    "version": entry.version,
                    "state": entry.state
                })
            else:
                self.metrics.increment_counter('cache_misses')
                return web.json_response({
                    "success": False,
                    "error": "Key not found"
                }, status=404)
                
        except Exception as e:
            logger.error(f"Error getting cache: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def set_cache(self, request):
        """Set value in cache"""
        start_time = time.time()
        
        try:
            key = request.match_info['key']
            data = await request.json()
            value = data.get('value')
            
            # Get or increment version
            version = self.version_tracker.get(key, 0) + 1
            self.version_tracker[key] = version
            
            # Evict if needed (LRU)
            if len(self.cache) >= self.max_size and key not in self.cache:
                self.cache.popitem(last=False)
                self.metrics.increment_counter('cache_evictions')
                
            # Add or update entry
            entry = CacheEntry(key, value, version)
            self.cache[key] = entry
            self.cache.move_to_end(key)
            
            # Invalidate other caches
            await self._invalidate_peers(key, version)
            
            self.metrics.increment_counter('cache_sets')
            latency = (time.time() - start_time) * 1000
            self.metrics.record_latency('cache_set', latency)
            
            return web.json_response({
                "success": True,
                "key": key,
                "version": version
            })
            
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def delete_cache(self, request):
        """Delete key from cache"""
        try:
            key = request.match_info['key']
            
            if key in self.cache:
                del self.cache[key]
                
                # Invalidate peers
                await self._invalidate_peers(key, -1)
                
                self.metrics.increment_counter('cache_deletes')
                
                return web.json_response({
                    "success": True,
                    "key": key
                })
            else:
                return web.json_response({
                    "success": False,
                    "error": "Key not found"
                }, status=404)
                
        except Exception as e:
            logger.error(f"Error deleting cache: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def handle_invalidate(self, request):
        """Handle cache invalidation from peer"""
        try:
            data = await request.json()
            key = data.get('key')
            version = data.get('version')
            
            if key in self.cache:
                entry = self.cache[key]
                
                # Invalidate if version is newer
                if version > entry.version or version == -1:
                    entry.state = "Invalid"
                    del self.cache[key]
                    logger.info(f"Invalidated cache key: {key}")
                    
            return web.json_response({"success": True})
            
        except Exception as e:
            logger.error(f"Error handling invalidation: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def _invalidate_peers(self, key: str, version: int):
        """Send invalidation message to peer caches"""
        message = Message(
            MessageType.CACHE_INVALIDATE,
            self.node_id,
            {"key": key, "version": version}
        )
        
        await self.raft.message_passing.broadcast_message(self.peers, message)

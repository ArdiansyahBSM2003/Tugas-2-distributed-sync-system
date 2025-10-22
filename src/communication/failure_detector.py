import asyncio
import time
import logging
from typing import Dict, Set, Callable

logger = logging.getLogger(__name__)

from src.communication.message_passing import MessagePassing, Message, MessageType

class FailureDetector:
    """Detect failed nodes using heartbeat mechanism"""
    
    def __init__(self, node_id: str, peers: list, 
                 heartbeat_interval: int = 1, 
                 timeout_threshold: int = 5):
        self.node_id = node_id
        self.peers = peers
        self.heartbeat_interval = heartbeat_interval
        self.timeout_threshold = timeout_threshold
        
        self.last_heartbeat: Dict[str, float] = {}
        self.failed_nodes: Set[str] = set()
        self.message_passing = MessagePassing(node_id)
        self.running = False
        self.callbacks: list = []
        
        # Initialize heartbeat times
        for peer in peers:
            self.last_heartbeat[peer] = time.time()
            
    def register_failure_callback(self, callback: Callable):
        """Register callback for node failure events"""
        self.callbacks.append(callback)
        
    async def start(self):
        """Start failure detector"""
        await self.message_passing.start()
        self.running = True
        asyncio.create_task(self._heartbeat_loop())
        asyncio.create_task(self._check_failures_loop())
        logger.info(f"Failure detector started for {self.node_id}")
        
    async def stop(self):
        """Stop failure detector"""
        self.running = False
        await self.message_passing.stop()
        
    async def _heartbeat_loop(self):
        """Send periodic heartbeats to all peers"""
        while self.running:
            message = Message(
                MessageType.HEARTBEAT,
                self.node_id,
                {"timestamp": time.time()}
            )
            await self.message_passing.broadcast_message(self.peers, message)
            await asyncio.sleep(self.heartbeat_interval)
            
    async def _check_failures_loop(self):
        """Check for node failures"""
        while self.running:
            current_time = time.time()
            newly_failed = set()
            
            for peer in self.peers:
                last_seen = self.last_heartbeat.get(peer, 0)
                if current_time - last_seen > self.timeout_threshold:
                    if peer not in self.failed_nodes:
                        newly_failed.add(peer)
                        self.failed_nodes.add(peer)
                        logger.warning(f"Node {peer} detected as failed")
                        
            # Notify callbacks
            for node in newly_failed:
                for callback in self.callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(node)
                        else:
                            callback(node)
                    except Exception as e:
                        logger.error(f"Error in failure callback: {e}")
                        
            await asyncio.sleep(self.heartbeat_interval)
            
    def record_heartbeat(self, peer: str):
        """Record heartbeat from peer"""
        self.last_heartbeat[peer] = time.time()
        if peer in self.failed_nodes:
            self.failed_nodes.remove(peer)
            logger.info(f"Node {peer} recovered")
            
    def is_alive(self, peer: str) -> bool:
        """Check if peer is alive"""
        return peer not in self.failed_nodes
        
    def get_alive_peers(self) -> list:
        """Get list of alive peers"""
        return [peer for peer in self.peers if self.is_alive(peer)]
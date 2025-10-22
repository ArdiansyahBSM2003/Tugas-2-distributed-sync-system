import asyncio
import logging
from aiohttp import web

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from src.consensus.raft import RaftNode
from src.communication.message_passing import Message, MessageType
from src.communication.failure_detector import FailureDetector
from src.utils.metrics import MetricsCollector

class BaseNode:
    """Base class for all distributed nodes"""
    
    def __init__(self, node_id: str, host: str, port: int, peers: list):
        self.node_id = node_id
        self.host = host
        self.port = port
        self.peers = peers
        
        # Core components
        self.raft = RaftNode(node_id, peers)
        self.failure_detector = FailureDetector(node_id, peers)
        self.metrics = MetricsCollector()
        
        # Web server
        self.app = web.Application()
        self.runner = None
        self.setup_routes()
        
    def setup_routes(self):
        """Setup HTTP routes"""
        self.app.router.add_post('/message', self.handle_message)
        self.app.router.add_get('/status', self.handle_status)
        self.app.router.add_get('/metrics', self.handle_metrics)
        
    async def start(self):
        """Start node"""
        await self.raft.start()
        await self.failure_detector.start()
        
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()
        
        logger.info(f"Node {self.node_id} started on {self.host}:{self.port}")
    
    async def stop(self):
        """Stop node"""
        await self.raft.stop()
        await self.failure_detector.stop()
        if self.runner:
            await self.runner.cleanup()
        
    async def handle_message(self, request):
        """Handle incoming messages"""
        try:
            data = await request.json()
            message = Message.from_dict(data)
            
            # Record heartbeat
            if message.type == MessageType.HEARTBEAT:
                self.failure_detector.record_heartbeat(message.sender)
                return web.json_response({"status": "ok"})
                
            # Handle Raft messages
            elif message.type == MessageType.VOTE_REQUEST:
                response = await self.raft.handle_vote_request(message)
                return web.json_response(response)
                
            elif message.type == MessageType.APPEND_ENTRIES:
                response = await self.raft.handle_append_entries(message)
                return web.json_response(response)
                
            return web.json_response({"status": "unknown_message_type"})
            
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return web.json_response({"error": str(e)}, status=500)
            
    async def handle_status(self, request):
        """Handle status request"""
        return web.json_response({
            "node_id": self.node_id,
            "state": self.raft.state.value,
            "term": self.raft.current_term,
            "is_leader": self.raft.is_leader(),
            "alive_peers": self.failure_detector.get_alive_peers()
        })
        
    async def handle_metrics(self, request):
        """Handle metrics request"""
        return web.json_response(self.metrics.get_summary())

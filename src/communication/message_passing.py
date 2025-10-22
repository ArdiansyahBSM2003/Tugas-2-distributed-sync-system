import asyncio
import logging
from typing import Dict, Any, Optional
from aiohttp import ClientSession, ClientError

logger = logging.getLogger(__name__)

class MessageType:
    """Message types for inter-node communication"""
    HEARTBEAT = "heartbeat"
    VOTE_REQUEST = "vote_request"
    VOTE_RESPONSE = "vote_response"
    APPEND_ENTRIES = "append_entries"
    LOCK_REQUEST = "lock_request"
    LOCK_RELEASE = "lock_release"
    QUEUE_PUSH = "queue_push"
    QUEUE_POP = "queue_pop"
    CACHE_GET = "cache_get"
    CACHE_SET = "cache_set"
    CACHE_INVALIDATE = "cache_invalidate"

class Message:
    """Message wrapper for inter-node communication"""
    
    def __init__(self, msg_type: str, sender: str, data: Dict[str, Any], term: int = 0):
        self.type = msg_type
        self.sender = sender
        self.data = data
        self.term = term
        
    def to_dict(self) -> Dict:
        return {
            "type": self.type,
            "sender": self.sender,
            "data": self.data,
            "term": self.term
        }
        
    @staticmethod
    def from_dict(d: Dict) -> 'Message':
        return Message(d["type"], d["sender"], d["data"], d.get("term", 0))

class MessagePassing:
    """Handle message passing between nodes"""
    
    def __init__(self, node_id: str):
        self.node_id = node_id
        self.session: Optional[ClientSession] = None
        
    async def start(self):
        """Start message passing service"""
        self.session = ClientSession()
        
    async def stop(self):
        """Stop message passing service"""
        if self.session:
            await self.session.close()
            
    async def send_message(self, target: str, message: Message) -> Optional[Dict]:
        """Send message to target node"""
        if not self.session:
            logger.error("MessagePassing not started")
            return None
            
        try:
            url = f"http://{target}/message"
            async with self.session.post(
                url, 
                json=message.to_dict(),
                timeout=5
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"Failed to send to {target}: {response.status}")
                    return None
        except ClientError as e:
            logger.debug(f"Error sending to {target}: {e}")
            return None
        except asyncio.TimeoutError:
            logger.debug(f"Timeout sending to {target}")
            return None
            
    async def broadcast_message(self, targets: list, message: Message) -> Dict[str, Any]:
        """Broadcast message to multiple targets"""
        tasks = [self.send_message(target, message) for target in targets]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        responses = {}
        for target, result in zip(targets, results):
            if isinstance(result, Exception):
                responses[target] = {"error": str(result)}
            else:
                responses[target] = result
                
        return responses

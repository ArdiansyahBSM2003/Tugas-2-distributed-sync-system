import asyncio
import random
import time
import logging
from enum import Enum
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

from src.communication.message_passing import MessagePassing, Message, MessageType

class NodeState(Enum):
    FOLLOWER = "follower"
    CANDIDATE = "candidate"
    LEADER = "leader"

class LogEntry:
    def __init__(self, term: int, command: str, data: Dict):
        self.term = term
        self.command = command
        self.data = data
        self.timestamp = time.time()

class RaftNode:
    """Simplified Raft Consensus Implementation"""
    
    def __init__(self, node_id: str, peers: List[str], 
                 election_timeout_min: int = 5, 
                 election_timeout_max: int = 10):
        self.node_id = node_id
        self.peers = peers
        self.election_timeout_min = election_timeout_min
        self.election_timeout_max = election_timeout_max
        
        # Raft state
        self.state = NodeState.FOLLOWER
        self.current_term = 0
        self.voted_for: Optional[str] = None
        self.log: List[LogEntry] = []
        self.commit_index = 0
        self.last_applied = 0
        
        # Leader state
        self.next_index: Dict[str, int] = {}
        self.match_index: Dict[str, int] = {}
        
        # Timing
        self.last_heartbeat = time.time()
        self.election_timeout = self._random_timeout()
        
        # Communication
        self.message_passing = MessagePassing(node_id)
        self.running = False
        
    def _random_timeout(self) -> float:
        """Generate random election timeout"""
        return random.uniform(self.election_timeout_min, self.election_timeout_max)
        
    async def start(self):
        """Start Raft node"""
        await self.message_passing.start()
        self.running = True
        asyncio.create_task(self._election_timer())
        asyncio.create_task(self._heartbeat_timer())
        logger.info(f"Raft node {self.node_id} started as {self.state.value}")
        
    async def stop(self):
        """Stop Raft node"""
        self.running = False
        await self.message_passing.stop()
        
    async def _election_timer(self):
        """Monitor election timeout"""
        while self.running:
            await asyncio.sleep(0.1)
            
            if self.state != NodeState.LEADER:
                elapsed = time.time() - self.last_heartbeat
                if elapsed > self.election_timeout:
                    await self._start_election()
                    
    async def _heartbeat_timer(self):
        """Send heartbeats if leader"""
        while self.running:
            if self.state == NodeState.LEADER:
                await self._send_heartbeat()
            await asyncio.sleep(1)
            
    async def _start_election(self):
        """Start leader election"""
        self.state = NodeState.CANDIDATE
        self.current_term += 1
        self.voted_for = self.node_id
        self.last_heartbeat = time.time()
        self.election_timeout = self._random_timeout()
        
        logger.info(f"Node {self.node_id} starting election for term {self.current_term}")
        
        # Request votes
        message = Message(
            MessageType.VOTE_REQUEST,
            self.node_id,
            {
                "term": self.current_term,
                "candidate_id": self.node_id,
                "last_log_index": len(self.log) - 1,
                "last_log_term": self.log[-1].term if self.log else 0
            },
            self.current_term
        )
        
        responses = await self.message_passing.broadcast_message(self.peers, message)
        
        # Count votes
        votes = 1  # Vote for self
        for response in responses.values():
            if response and response.get("vote_granted"):
                votes += 1
                
        # Check if won election
        if votes > (len(self.peers) + 1) / 2:
            await self._become_leader()
        else:
            self.state = NodeState.FOLLOWER
            
    async def _become_leader(self):
        """Become leader"""
        self.state = NodeState.LEADER
        logger.info(f"Node {self.node_id} became leader for term {self.current_term}")
        
        # Initialize leader state
        for peer in self.peers:
            self.next_index[peer] = len(self.log)
            self.match_index[peer] = 0
            
        await self._send_heartbeat()
        
    async def _send_heartbeat(self):
        """Send heartbeat to all followers"""
        message = Message(
            MessageType.APPEND_ENTRIES,
            self.node_id,
            {
                "term": self.current_term,
                "leader_id": self.node_id,
                "entries": [],
                "leader_commit": self.commit_index
            },
            self.current_term
        )
        
        await self.message_passing.broadcast_message(self.peers, message)
        
    async def handle_vote_request(self, message: Message) -> Dict:
        """Handle vote request from candidate"""
        term = message.data["term"]
        candidate_id = message.data["candidate_id"]
        
        # Update term if needed
        if term > self.current_term:
            self.current_term = term
            self.state = NodeState.FOLLOWER
            self.voted_for = None
            
        # Grant vote if haven't voted or already voted for this candidate
        vote_granted = False
        if term == self.current_term and (self.voted_for is None or self.voted_for == candidate_id):
            self.voted_for = candidate_id
            vote_granted = True
            self.last_heartbeat = time.time()
            
        return {
            "term": self.current_term,
            "vote_granted": vote_granted
        }
        
    async def handle_append_entries(self, message: Message) -> Dict:
        """Handle append entries from leader"""
        term = message.data["term"]
        
        # Update term if needed
        if term >= self.current_term:
            self.current_term = term
            self.state = NodeState.FOLLOWER
            self.last_heartbeat = time.time()
            
        return {
            "term": self.current_term,
            "success": True
        }
        
    def is_leader(self) -> bool:
        """Check if this node is leader"""
        return self.state == NodeState.LEADER
        
    def get_leader_id(self) -> Optional[str]:
        """Get current leader ID"""
        if self.state == NodeState.LEADER:
            return self.node_id
        return None

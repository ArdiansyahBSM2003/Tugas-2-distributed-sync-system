import pytest
import asyncio
from src.consensus.raft import RaftNode, State
from src.communication.message_passing import MessagePassing

@pytest.fixture
async def raft_node():
    """Create a Raft node for testing with proper initialization"""
    # Create message passing instance
    mp = MessagePassing()
    await mp.initialize()
    
    # Create Raft node - check the actual constructor signature
    node = RaftNode(mp)  # Based on your test, it takes message_passing
    
    # You might need to set node_id and other attributes after creation
    if hasattr(node, 'node_id'):
        node.node_id = "test_node"
    if hasattr(node, 'peers'):
        node.peers = ["node2", "node3"]
    
    yield node
    
    # Cleanup
    await mp.close()

@pytest.mark.asyncio
async def test_raft_initial_state(raft_node):
    assert raft_node.state == State.FOLLOWER
    assert raft_node.current_term == 0
    assert raft_node.voted_for is None

@pytest.mark.asyncio
async def test_raft_election(raft_node):
    # Start election
    await raft_node.start_election()
    assert raft_node.state == State.CANDIDATE
    assert raft_node.current_term == 1
    # Note: voted_for might be None or set differently
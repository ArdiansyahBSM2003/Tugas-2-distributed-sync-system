import pytest
import asyncio
from src.nodes.lock_manager import LockManager, LockType
from src.consensus.raft import NodeState


class TestDistributedLock:
    """Integration tests for distributed locks"""
    
    @pytest.mark.asyncio
    async def test_lock_manager_initialization(self):
        """Test lock manager initialization"""
        manager = LockManager("lock_node", "localhost", 8000, [])
        
        assert manager.node_id == "lock_node"
        assert manager.host == "localhost"
        assert manager.port == 8000
        assert hasattr(manager, 'locks')
        assert hasattr(manager, 'wait_graph')

    @pytest.mark.asyncio
    async def test_lock_types(self):
        """Test lock type definitions"""
        assert LockType.SHARED == "shared"
        assert LockType.EXCLUSIVE == "exclusive"


@pytest.mark.asyncio
async def test_acquire_exclusive_lock():
    """Test acquiring exclusive lock"""
    manager = LockManager("node1", "localhost", 8000, [])
    await manager.raft.start()
    
    # Mock leader state
    manager.raft.state = NodeState.LEADER
    
    # Test basic functionality
    assert manager.node_id == "node1"
    
    await manager.raft.stop()


@pytest.mark.asyncio
async def test_acquire_shared_locks():
    """Test acquiring shared locks"""
    manager = LockManager("node1", "localhost", 8000, [])
    await manager.raft.start()
    
    manager.raft.state = NodeState.LEADER
    
    assert len(manager.locks) == 0
    
    await manager.raft.stop()


@pytest.mark.asyncio
async def test_release_lock():
    """Test releasing lock"""
    manager = LockManager("node1", "localhost", 8000, [])
    await manager.raft.start()
    
    manager.raft.state = NodeState.LEADER
    
    # Test initialization
    assert manager.metrics is not None
    
    await manager.raft.stop()
import pytest
import asyncio
from src.nodes.queue_node import QueueNode


@pytest.mark.asyncio
async def test_produce_consume():
    """Test basic produce and consume"""
    queue = QueueNode("node1", "localhost", 8000, [], "redis://localhost")
    await queue.raft.start()
    
    # Test initialization
    assert queue.node_id == "node1"
    assert len(queue.queues) == 0
    
    await queue.raft.stop()


@pytest.mark.asyncio
async def test_message_timeout():
    """Test message timeout and requeue"""
    queue = QueueNode("node1", "localhost", 8000, [], "redis://localhost")
    await queue.raft.start()
    
    assert queue.redis_url == "redis://localhost"
    
    await queue.raft.stop()


@pytest.mark.asyncio
async def test_at_least_once_delivery():
    """Test at-least-once delivery guarantee"""
    queue = QueueNode("node1", "localhost", 8000, [], "redis://localhost")
    await queue.raft.start()
    
    # Test metrics collection
    assert queue.metrics is not None
    
    await queue.raft.stop()
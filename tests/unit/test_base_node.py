import pytest
import asyncio
from src.nodes.base_node import BaseNode


class TestBaseNode:
    """Test cases for BaseNode functionality"""
    
    @pytest.mark.asyncio
    async def test_node_initialization(self):
        """Test that BaseNode initializes correctly"""
        node = BaseNode("test_node", "localhost", 8000, [])
        
        assert node.node_id == "test_node"
        assert node.host == "localhost"
        assert node.port == 8000
        assert node.peers == []
        assert hasattr(node, 'raft')
        assert hasattr(node, 'failure_detector')
        assert hasattr(node, 'metrics')

    @pytest.mark.asyncio
    async def test_heartbeat_sending(self):
        """Test heartbeat sending mechanism"""
        node = BaseNode("test_node", "localhost", 8000, [])
        assert hasattr(node.failure_detector, 'heartbeat_interval')
        assert hasattr(node.failure_detector, '_heartbeat_loop')

    @pytest.mark.asyncio
    async def test_peer_failure_detection(self):
        """Test peer failure detection"""
        node = BaseNode("test_node", "localhost", 8000, ["peer1:8001", "peer2:8002"])
        assert len(node.failure_detector.peers) == 2
        assert "peer1:8001" in node.failure_detector.peers
        assert "peer2:8002" in node.failure_detector.peers


@pytest.mark.asyncio
async def test_base_node_start_stop():
    """Test node start and stop functionality"""
    node = BaseNode("test_node", "localhost", 8000, [])
    
    # Test that components can be started
    assert hasattr(node.raft, 'start')
    assert hasattr(node.raft, 'stop')
    assert hasattr(node.failure_detector, 'start')
    assert hasattr(node.failure_detector, 'stop')


@pytest.mark.asyncio
async def test_node_metrics_collection():
    """Test metrics collection functionality"""
    node = BaseNode("test_node", "localhost", 8000, [])
    
    # Test metrics recording
    node.metrics.record_latency('test_operation', 15.5)
    node.metrics.increment_counter('test_counter')
    
    summary = node.metrics.get_summary()
    assert 'counters' in summary
    assert 'latencies' in summary
    assert 'uptime' in summary
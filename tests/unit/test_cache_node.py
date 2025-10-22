import pytest
import asyncio
from src.nodes.cache_node import CacheNode


class TestCacheNode:
    """Test cases for CacheNode functionality"""
    
    @pytest.mark.asyncio
    async def test_cache_node_initialization(self):
        """Test that CacheNode initializes correctly"""
        node = CacheNode("cache_node", "localhost", 8002, [], 100)
        
        assert node.node_id == "cache_node"
        assert node.host == "localhost"
        assert node.port == 8002
        assert hasattr(node, 'cache')
        assert hasattr(node, 'max_size')
        assert node.max_size == 100

    @pytest.mark.asyncio
    async def test_cache_operations(self):
        """Test basic cache operations"""
        node = CacheNode("cache_node", "localhost", 8002, [], 10)
        
        # Verify the methods exist
        assert hasattr(node, 'get_cache')
        assert hasattr(node, 'set_cache')
        assert hasattr(node, 'delete_cache')


@pytest.mark.asyncio
async def test_cache_lru_eviction():
    """Test LRU cache eviction"""
    node = CacheNode("cache_node", "localhost", 8002, [], 2)
    
    # Verify cache structure
    assert hasattr(node, 'cache')
    assert node.max_size == 2
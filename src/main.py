import asyncio
import logging
import sys
import os
from src.nodes.lock_manager import LockManager
from src.nodes.queue_node import QueueNode
from src.nodes.cache_node import CacheNode
from src.utils.config import Config

logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def start_node(node_type: str):
    """Start a node based on type"""
    peers = Config.get_peer_nodes()
    
    if node_type == "lock":
        node = LockManager(
            Config.NODE_ID,
            Config.NODE_HOST,
            Config.NODE_PORT,
            peers
        )
    elif node_type == "queue":
        redis_url = f"redis://{Config.REDIS_HOST}:{Config.REDIS_PORT}/{Config.REDIS_DB}"
        node = QueueNode(
            Config.NODE_ID,
            Config.NODE_HOST,
            Config.NODE_PORT,
            peers,
            redis_url
        )
    elif node_type == "cache":
        node = CacheNode(
            Config.NODE_ID,
            Config.NODE_HOST,
            Config.NODE_PORT,
            peers,
            Config.CACHE_SIZE
        )
    else:
        raise ValueError(f"Unknown node type: {node_type}")
    
    logger.info(f"Starting {node_type} node: {Config.NODE_ID}")
    await node.start()
    
    # Keep running
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        await node.stop()

if __name__ == "__main__":
    node_type = sys.argv[1] if len(sys.argv) > 1 else "lock"
    asyncio.run(start_node(node_type))

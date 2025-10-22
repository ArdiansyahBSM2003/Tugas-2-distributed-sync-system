import os
from typing import List

class Config:
    """Configuration manager for distributed system"""
    
    # Node Configuration
    NODE_ID = os.getenv('NODE_ID', 'node1')
    NODE_HOST = os.getenv('NODE_HOST', 'localhost')
    NODE_PORT = int(os.getenv('NODE_PORT', 8000))
    
    # Redis Configuration
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    REDIS_DB = int(os.getenv('REDIS_DB', 0))
    
    # Cluster Configuration
    CLUSTER_NODES = os.getenv('CLUSTER_NODES', 'localhost:8000,localhost:8001,localhost:8002').split(',')
    HEARTBEAT_INTERVAL = int(os.getenv('HEARTBEAT_INTERVAL', 1))
    ELECTION_TIMEOUT_MIN = int(os.getenv('ELECTION_TIMEOUT_MIN', 5))
    ELECTION_TIMEOUT_MAX = int(os.getenv('ELECTION_TIMEOUT_MAX', 10))
    
    # Cache Configuration
    CACHE_SIZE = int(os.getenv('CACHE_SIZE', 1000))
    CACHE_TTL = int(os.getenv('CACHE_TTL', 300))
    
    # Queue Configuration
    QUEUE_MAX_SIZE = int(os.getenv('QUEUE_MAX_SIZE', 10000))
    MESSAGE_RETENTION = int(os.getenv('MESSAGE_RETENTION', 3600))
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/node.log')
    
    # Performance
    MAX_CONNECTIONS = int(os.getenv('MAX_CONNECTIONS', 100))
    REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', 30))
    
    # Redis optional mode (for development without Redis)
    REDIS_REQUIRED = os.getenv('REDIS_REQUIRED', 'false').lower() == 'true'
    
    @classmethod
    def get_peer_nodes(cls) -> List[str]:
        """Get list of peer nodes excluding self"""
        self_address = f"{cls.NODE_HOST}:{cls.NODE_PORT}"
        return [node for node in cls.CLUSTER_NODES if node != self_address]
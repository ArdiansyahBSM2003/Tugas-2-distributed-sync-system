import time
from typing import Dict
from collections import defaultdict

class MetricsCollector:
    """Collect and track system metrics"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self.counters = defaultdict(int)
        self.start_time = time.time()
        
    def record_latency(self, operation: str, latency: float):
        """Record operation latency in milliseconds"""
        self.metrics[f"{operation}_latency"].append(latency)
        
    def increment_counter(self, counter_name: str, value: int = 1):
        """Increment a counter"""
        self.counters[counter_name] += value
        
    def get_average_latency(self, operation: str) -> float:
        """Get average latency for an operation"""
        latencies = self.metrics.get(f"{operation}_latency", [])
        return sum(latencies) / len(latencies) if latencies else 0
        
    def get_percentile(self, operation: str, percentile: float) -> float:
        """Get percentile latency (e.g., 95th percentile)"""
        latencies = sorted(self.metrics.get(f"{operation}_latency", []))
        if not latencies:
            return 0
        index = int(len(latencies) * percentile / 100)
        return latencies[min(index, len(latencies) - 1)]
        
    def get_throughput(self, operation: str) -> float:
        """Get operations per second"""
        elapsed = time.time() - self.start_time
        count = self.counters.get(f"{operation}_count", 0)
        return count / elapsed if elapsed > 0 else 0
        
    def get_summary(self) -> Dict:
        """Get summary of all metrics"""
        operations = set()
        for key in self.metrics.keys():
            if key.endswith('_latency'):
                operations.add(key.replace('_latency', ''))
        
        summary = {
            "counters": dict(self.counters),
            "uptime": time.time() - self.start_time,
            "latencies": {}
        }
        
        for op in operations:
            summary["latencies"][op] = {
                "avg": self.get_average_latency(op),
                "p50": self.get_percentile(op, 50),
                "p95": self.get_percentile(op, 95),
                "p99": self.get_percentile(op, 99)
            }
        
        return summary
        
    def reset(self):
        """Reset all metrics"""
        self.metrics.clear()
        self.counters.clear()
        self.start_time = time.time()
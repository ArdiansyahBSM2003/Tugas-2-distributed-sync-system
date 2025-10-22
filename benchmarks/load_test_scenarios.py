import asyncio
import aiohttp
import time
import statistics
from typing import List

class LoadTester:
    """Performance benchmarking tool"""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.results = []
        
    async def test_cache_throughput(self, num_requests: int = 100):
        """Test cache throughput"""
        async with aiohttp.ClientSession() as session:
            tasks = []
            start_time = time.time()
            
            for i in range(num_requests):
                task = self._cache_request(session, f"key_{i}", f"value_{i}")
                tasks.append(task)
                
            latencies = await asyncio.gather(*tasks)
            
            # Filter out failed requests
            successful_latencies = [lat for lat in latencies if lat is not None]
            
            elapsed = time.time() - start_time
            throughput = len(successful_latencies) / elapsed if elapsed > 0 else 0
            
            if successful_latencies:
                return {
                    "throughput": throughput,
                    "success_rate": len(successful_latencies) / num_requests,
                    "avg_latency": statistics.mean(successful_latencies),
                    "p95_latency": statistics.quantiles(successful_latencies, n=20)[18] if len(successful_latencies) >= 20 else statistics.mean(successful_latencies),
                    "p99_latency": statistics.quantiles(successful_latencies, n=100)[98] if len(successful_latencies) >= 100 else statistics.mean(successful_latencies)
                }
            else:
                return {
                    "throughput": 0,
                    "success_rate": 0,
                    "avg_latency": 0,
                    "p95_latency": 0,
                    "p99_latency": 0
                }
            
    async def _cache_request(self, session, key, value):
        """Single cache request with error handling"""
        start = time.time()
        try:
            async with session.post(
                f"{self.base_url}/cache/{key}",
                json={"value": value},
                timeout=10
            ) as response:
                try:
                    await response.json()
                except:
                    pass
                return (time.time() - start) * 1000
        except Exception as e:
            print(f"Error for key {key}: {e}")
            return None
        
    async def run_benchmark_suite(self):
        """Run complete benchmark suite"""
        print("Starting benchmark suite...")
        
        # Cache throughput test
        print("\n=== Cache Throughput Test ===")
        cache_results = await self.test_cache_throughput(100)
        print(f"Throughput: {cache_results['throughput']:.2f} req/s")
        print(f"Success Rate: {cache_results['success_rate']:.1%}")
        print(f"Avg Latency: {cache_results['avg_latency']:.2f} ms")
        print(f"P95 Latency: {cache_results['p95_latency']:.2f} ms")
        print(f"P99 Latency: {cache_results['p99_latency']:.2f} ms")

if __name__ == "__main__":
    tester = LoadTester("http://localhost:8002")
    asyncio.run(tester.run_benchmark_suite())
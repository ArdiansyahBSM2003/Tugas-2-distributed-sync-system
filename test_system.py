import asyncio
import aiohttp
import sys

async def test_system():
    """Simple system test"""
    
    print("\n" + "="*60)
    print("DISTRIBUTED SYNC SYSTEM - SYSTEM TEST")
    print("="*60)
    
    base_urls = {
        'lock': 'http://localhost:8000',
        'queue': 'http://localhost:8001',
        'cache': 'http://localhost:8002'
    }
    
    async with aiohttp.ClientSession() as session:
        
        # Test 1: Check node status
        print("\n[TEST 1] Checking Node Status...")
        for node_type, url in base_urls.items():
            try:
                async with session.get(f"{url}/status") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        print(f"✓ {node_type.upper()} Node: {data['node_id']} - {data['state']}")
                    else:
                        print(f"✗ {node_type.upper()} Node: Failed (HTTP {resp.status})")
            except Exception as e:
                print(f"✗ {node_type.upper()} Node: Not running ({str(e)[:50]})")
        
        # Test 2: Cache operations
        print("\n[TEST 2] Testing Cache Operations...")
        try:
            # Set cache
            async with session.post(
                f"{base_urls['cache']}/cache/test_key",
                json={"value": "test_value"}
            ) as resp:
                if resp.status == 200:
                    print("✓ Cache SET successful")
                else:
                    print(f"✗ Cache SET failed: {resp.status}")
            
            # Get cache
            async with session.get(f"{base_urls['cache']}/cache/test_key") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get('value') == 'test_value':
                        print("✓ Cache GET successful")
                    else:
                        print("✗ Cache GET returned wrong value")
                else:
                    print(f"✗ Cache GET failed: {resp.status}")
        except Exception as e:
            print(f"✗ Cache test failed: {e}")
        
        # Test 3: Queue operations
        print("\n[TEST 3] Testing Queue Operations...")
        try:
            # Push message
            async with session.post(
                f"{base_urls['queue']}/queue/test_queue/push",
                json={"message": "Hello World"}
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✓ Queue PUSH successful (size: {data.get('queue_size')})")
                    message_id = data.get('message_id')
                else:
                    print(f"✗ Queue PUSH failed: {resp.status}")
                    message_id = None
            
            # Pop message
            async with session.post(f"{base_urls['queue']}/queue/test_queue/pop") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✓ Queue POP successful")
                    
                    # Acknowledge message
                    if message_id:
                        async with session.post(
                            f"{base_urls['queue']}/queue/test_queue/ack",
                            json={"message_id": data.get('message_id')}
                        ) as ack_resp:
                            if ack_resp.status == 200:
                                print("✓ Queue ACK successful")
                            else:
                                print(f"✗ Queue ACK failed: {ack_resp.status}")
                else:
                    print(f"✗ Queue POP failed: {resp.status}")
        except Exception as e:
            print(f"✗ Queue test failed: {e}")
        
        # Test 4: Lock operations
        print("\n[TEST 4] Testing Lock Operations...")
        try:
            # Acquire lock
            async with session.post(
                f"{base_urls['lock']}/lock/acquire",
                json={
                    "resource_id": "test_resource",
                    "lock_type": "exclusive",
                    "requester": "test_client"
                }
            ) as resp:
                result = await resp.json()
                if resp.status == 200:
                    print("✓ Lock ACQUIRE successful")
                elif resp.status == 403:
                    print(f"⚠ Lock ACQUIRE: Not leader (leader: {result.get('leader')})")
                else:
                    print(f"✗ Lock ACQUIRE failed: {resp.status}")
            
            # Release lock
            async with session.post(
                f"{base_urls['lock']}/lock/release",
                json={
                    "resource_id": "test_resource",
                    "requester": "test_client"
                }
            ) as resp:
                if resp.status == 200:
                    print("✓ Lock RELEASE successful")
                elif resp.status == 403:
                    print("⚠ Lock RELEASE: Not leader")
                else:
                    print(f"✗ Lock RELEASE failed: {resp.status}")
        except Exception as e:
            print(f"✗ Lock test failed: {e}")
        
        # Test 5: Get metrics
        print("\n[TEST 5] Getting Metrics...")
        for node_type, url in base_urls.items():
            try:
                async with session.get(f"{url}/metrics") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        uptime = data.get('uptime', 0)
                        counters = data.get('counters', {})
                        print(f"✓ {node_type.upper()} Metrics: uptime={uptime:.1f}s, operations={sum(counters.values())}")
                    else:
                        print(f"✗ {node_type.upper()} Metrics failed")
            except Exception as e:
                print(f"✗ {node_type.upper()} Metrics: {str(e)[:50]}")
    
    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        asyncio.run(test_system())
    except KeyboardInterrupt:
        print("\nTest interrupted")
        sys.exit(0)
from locust import HttpUser, task, between
import random

class CacheUser(HttpUser):
    """Test cache operations"""
    wait_time = between(0.5, 2)
    
    @task(3)
    def set_cache(self):
        key = f"key_{random.randint(1, 100)}"
        value = f"value_{random.randint(1, 1000)}"
        self.client.post(f"/cache/{key}", json={"value": value})
    
    @task(5)
    def get_cache(self):
        key = f"key_{random.randint(1, 100)}"
        self.client.get(f"/cache/{key}")
    
    @task(1)
    def delete_cache(self):
        key = f"key_{random.randint(1, 100)}"
        self.client.delete(f"/cache/{key}")


class QueueUser(HttpUser):
    """Test queue operations"""
    wait_time = between(0.5, 2)
    
    @task(3)
    def push_message(self):
        self.client.post(
            "/queue/test_queue/push",
            json={"data": f"message_{random.randint(1, 1000)}"}
        )
    
    @task(2)
    def pop_message(self):
        response = self.client.post("/queue/test_queue/pop")
        if response.status_code == 200:
            data = response.json()
            if "message_id" in data:
                self.client.post(
                    "/queue/test_queue/ack",
                    json={"message_id": data["message_id"]}
                )
    
    @task(1)
    def get_queue_size(self):
        self.client.get("/queue/test_queue/size")


class LockUser(HttpUser):
    """Test lock operations"""
    wait_time = between(1, 3)
    
    @task
    def acquire_and_release_lock(self):
        resource = f"resource_{random.randint(1, 10)}"
        requester = f"client_{random.randint(1, 5)}"
        
        # Try to acquire lock
        response = self.client.post(
            "/lock/acquire",
            json={
                "resource_id": resource,
                "lock_type": "exclusive",
                "requester": requester
            }
        )
        
        # If successful, release it
        if response.status_code == 200:
            self.client.post(
                "/lock/release",
                json={
                    "resource_id": resource,
                    "requester": requester
                }
            )
import subprocess
import time
import os

def start_node(node_id, port, node_type):
    """Start a node in a new terminal"""
    env = os.environ.copy()
    env['NODE_ID'] = node_id
    env['NODE_PORT'] = str(port)
    env['NODE_HOST'] = 'localhost'
    env['CLUSTER_NODES'] = 'localhost:8000,localhost:8001,localhost:8002'
    env['REDIS_REQUIRED'] = 'false'
    
    cmd = f'start cmd /k "cd /d {os.getcwd()} && python -m src.main {node_type}"'
    subprocess.Popen(cmd, shell=True, env=env)

if __name__ == "__main__":
    print("Starting all nodes...")
    
    # Start Node 1 (Lock Manager)
    start_node('node1', 8000, 'lock')
    time.sleep(2)
    
    # Start Node 2 (Queue Node)
    start_node('node2', 8001, 'queue')
    time.sleep(2)
    
    # Start Node 3 (Cache Node)
    start_node('node3', 8002, 'cache')
    
    print("\nAll nodes started!")
    print("Wait 5 seconds for initialization...")
    time.sleep(5)
    print("\nRun test with: python test_system.py")
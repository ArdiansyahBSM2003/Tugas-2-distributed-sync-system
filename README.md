## Prerequisites

1. **Python 3.8+** - Download from https://www.python.org/downloads/
2. **Git Bash** (Optional) - For Unix-style commands

## Quick Start (Without Redis)

### Step 1: Install Dependencies

```cmd
pip install -r requirements.txt
```

### Step 2: Start Nodes (3 separate terminals/cmd windows)

**Terminal 1 - Lock Manager:**
```cmd
start_node1.bat
```

**Terminal 2 - Queue Node:**
```cmd
start_node2.bat
```

**Terminal 3 - Cache Node:**
```cmd
start_node3.bat
```

### Step 3: Test the System

Open a new terminal and run:
```cmd
python test_system.py
```

## Manual Start (Alternative Method)

### Terminal 1:
```cmd
set NODE_ID=node1
set NODE_PORT=8000
set REDIS_REQUIRED=false
python -m src.main lock
```

### Terminal 2:
```cmd
set NODE_ID=node2
set NODE_PORT=8001
set REDIS_REQUIRED=false
python -m src.main queue
```

### Terminal 3:
```cmd
set NODE_ID=node3
set NODE_PORT=8002
set REDIS_REQUIRED=false
python -m src.main cache
```

## With Redis (Optional)

### Install Redis on Windows:

1. Download Redis for Windows: https://github.com/microsoftarchive/redis/releases
2. Extract and run `redis-server.exe`
3. Set environment variable:
```cmd
set REDIS_REQUIRED=true
```

## Testing Individual Components

### Test Cache:
```cmd
curl http://localhost:8002/status
curl -X POST http://localhost:8002/cache/mykey -H "Content-Type: application/json" -d "{\"value\":\"myvalue\"}"
curl http://localhost:8002/cache/mykey
```

### Test Queue:
```cmd
curl http://localhost:8001/status
curl -X POST http://localhost:8001/queue/myqueue/push -H "Content-Type: application/json" -d "{\"data\":\"hello\"}"
```

### Test Lock:
```cmd
curl http://localhost:8000/status
```

## Troubleshooting

### Port Already in Use:
Check if ports 8000-8002 are free:
```cmd
netstat -ano | findstr :8000
netstat -ano | findstr :8001
netstat -ano | findstr :8002
```

Kill process if needed:
```cmd
taskkill /PID <process_id> /F
```

### Python Module Not Found:
Make sure you're in the project root directory:
```cmd
cd C:\Users\ardia\Music\distributed-sync-system
```

## Next Steps

- Run performance tests: `python benchmarks/load_test_scenarios.py`
- View documentation: Open `docs/architecture.md`
- Run unit tests: `pytest tests/`
# Deployment Guide
1. Copy .env.example to .env and edit REDIS_URL, NODE_PORT etc.
2. Build containers: docker-compose -f docker/docker-compose.yml up --build
3. Start nodes and ensure Redis is reachable.

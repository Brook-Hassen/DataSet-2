#!/bin/bash
# Cleanup script to stop containers and free up ports

set -e

echo "🧹 Cleaning up Quiz Platform resources..."

# Stop all Docker Compose services
echo "Stopping Docker containers..."
docker compose down --remove-orphans 2>/dev/null || true
docker compose -f docker-compose.test.yml down --remove-orphans 2>/dev/null || true

# Stop backend seed containers (if any)
if [ -d "repository_after/backend" ]; then
    cd repository_after/backend
    docker compose -f docker-compose.seed.yml down --remove-orphans 2>/dev/null || true
    cd - > /dev/null
fi

# Stop any quiz-related containers
echo "Removing quiz containers..."
docker ps -a | grep -E "quiz-backend|quiz-frontend|quiz-seed|quiz-backend-test|quiz-backend-seed" | awk '{print $1}' | xargs docker rm -f 2>/dev/null || true

# Kill processes using ports 5000 and 3000
echo "Freeing up ports..."
if lsof -ti:5000 > /dev/null 2>&1; then
    echo "  Stopping process on port 5000..."
    lsof -ti:5000 | xargs kill -9 2>/dev/null || true
fi

if lsof -ti:3000 > /dev/null 2>&1; then
    echo "  Stopping process on port 3000..."
    lsof -ti:3000 | xargs kill -9 2>/dev/null || true
fi

echo "✅ Cleanup complete!"
echo ""
echo "You can now run: docker compose up"


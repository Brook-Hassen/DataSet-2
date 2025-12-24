# Quiz Platform

Full-stack quiz platform built with Flask (backend) and React (frontend), containerized with Docker.

## Prerequisites

- Docker and Docker Compose

## Quick Start

```bash
# Build images
docker compose build

# Seed database
cd repository_after/backend
docker compose -f docker-compose.seed.yml up --build
cd ../..

# Start full application
docker compose up
```

**Access:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000

## Docker Commands

### Full Application

```bash
# Build and start (backend + frontend)
docker compose build
docker compose up

# Start in background
docker compose up -d

# Stop
docker compose down
```

### Backend Only

```bash
cd repository_after/backend
docker compose up --build
```

### Frontend Only

```bash
cd repository_after/frontend
docker compose up --build
```

### Seed Database

```bash
cd repository_after/backend
docker compose -f docker-compose.seed.yml up --build
```

### Run Tests

```bash
docker compose -f docker-compose.test.yml up --build --abort-on-container-exit
```

## Testing

The test suite includes:

- **Integration Tests** (`tests/integration/test_full_flow.py`): 18 tests covering complete user journeys, API contracts, state management, and edge cases
- **Edge Case Tests** (`tests/test_edge_cases.py`): 9 tests covering database constraints, race conditions, and boundary conditions

**Total: 27 tests**

Run tests:
```bash
docker compose -f docker-compose.test.yml up --build --abort-on-container-exit
```

## Troubleshooting

**Port conflicts:**
```bash
./cleanup.sh
docker compose up
```

**Reset database:**
```bash
docker compose down
docker volume rm quiz-platform_backend-data 2>/dev/null || true
cd repository_after/backend
docker compose -f docker-compose.seed.yml up --build
```

## API Endpoints

- `GET /api/quizzes` - List all quizzes
- `POST /api/quiz/start` - Start a quiz session
- `GET /api/quiz/session/<session_id>` - Get session details
- `POST /api/quiz/submit` - Submit quiz answers

# Developer Setup Guide

## Prerequisites
- Docker & Docker Compose
- Python 3.12+
- GitHub Personal Access Token (with repo access)

## Environment Variables
1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Update `.env` with your actual API keys (Gemini, OpenAI, or Anthropic) and GitHub token.

## Running the Application Locally
The easiest way to run the entire stack is with Docker Compose:

```bash
docker compose up -d
```
This will start:
- FastAPI Backend (Port 8000)
- PostgreSQL
- Redis
- ChromaDB
- Celery Worker

## Database Migrations
Run the migrations to create the database tables:
```bash
docker compose exec api alembic upgrade head
```
*(Or use `make migrate` if you have make installed).*

## Testing the Webhook
You can use `curl` to simulate a GitHub webhook locally:
```bash
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: ping" \
  -d '{"zen": "Keep it logically awesome."}'
```

## Running Tests
Run tests inside the container:
```bash
docker compose exec api pytest
```
Or locally (requires local dependencies):
```bash
make test
```

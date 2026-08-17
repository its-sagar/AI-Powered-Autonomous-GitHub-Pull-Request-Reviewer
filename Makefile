# ============================================================
# Makefile — Developer convenience commands
# ============================================================

.PHONY: help up down build dev test lint type-check migrate seed clean logs

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# --- Docker ---
up: ## Start all services
	docker compose up -d

down: ## Stop all services
	docker compose down

build: ## Rebuild all images
	docker compose build

logs: ## Tail logs
	docker compose logs -f api

# --- Development ---
dev: ## Start dev server with hot reload
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker: ## Start Celery worker
	celery -A app.workers.celery_app worker --loglevel=info --concurrency=4

flower: ## Start Celery Flower dashboard
	celery -A app.workers.celery_app flower --port=5555

# --- Database ---
migrate: ## Run Alembic migrations
	alembic upgrade head

makemigration: ## Create new migration
	alembic revision --autogenerate -m "$(msg)"

downgrade: ## Rollback last migration
	alembic downgrade -1

# --- Testing ---
test: ## Run all tests
	pytest tests/ -v

test-cov: ## Run tests with coverage report
	pytest tests/ -v --cov=app --cov-report=html

# --- Code Quality ---
lint: ## Run ruff linter
	ruff check app/ tests/

lint-fix: ## Auto-fix ruff issues
	ruff check --fix app/ tests/

format: ## Format code
	ruff format app/ tests/

type-check: ## Run mypy type checker
	mypy app/

security: ## Run bandit security scan
	bandit -r app/ -ll

# --- Cleanup ---
clean: ## Remove cache files
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null; \
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null; \
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null; \
	find . -name "*.pyc" -delete 2>/dev/null; \
	echo "Cleaned."

# --- Setup ---
install: ## Install dependencies
	pip install -r requirements.txt

setup: ## Full local setup
	cp .env.example .env && \
	pip install -r requirements.txt && \
	docker compose up -d postgres redis chromadb && \
	sleep 3 && \
	alembic upgrade head && \
	echo "✅ Setup complete. Run 'make dev' to start."

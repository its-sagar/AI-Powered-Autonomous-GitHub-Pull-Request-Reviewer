# AI-Powered Autonomous GitHub Pull Request Reviewer

A production-grade AI system that automatically reviews GitHub Pull Requests, detects bugs, security vulnerabilities, performance issues, and code quality problems, suggests fixes, tests the generated fixes in an isolated environment, and assists developers through a **Human-in-the-Loop (HITL)** workflow.

## Features
- **Multi-Agent Review Pipeline**: Planner, Bug, Security, Performance, Style, and Architecture agents.
- **Incremental RAG**: Automatically embeds only changed files using ChromaDB.
- **Human-in-the-Loop (HITL)**: Requires human approval before generating fixes, running tests, or creating PRs.
- **Docker Sandbox Testing**: Securely runs static analysis (Ruff, Bandit, Semgrep) and unit tests on generated fixes.
- **WebSocket Streaming**: Real-time progress updates on the dashboard.
- **LLM Agnostic**: Supports Gemini 2.5, OpenAI GPT, and Anthropic Claude.

## Getting Started
See [docs/setup.md](docs/setup.md) for full installation instructions.

### Quick Start
```bash
cp .env.example .env
# Edit .env to add your API keys
docker compose up -d
docker compose exec api alembic upgrade head
```

The application will be available at `http://localhost:8000`.
The live dashboard is at `http://localhost:8000/dashboard/index.html`.

## Documentation
- [Architecture Diagram](docs/architecture.md)
- [Developer Setup](docs/setup.md)

## License
MIT

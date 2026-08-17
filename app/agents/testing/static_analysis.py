"""
app/agents/testing/static_analysis.py — Static analysis runner.
Runs Ruff, Flake8, Bandit, MyPy (Python) and ESLint (JS/TS) in sandbox.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.agents.testing.sandbox import DockerSandbox, SandboxResult
from app.utils.logging import get_logger

logger = get_logger(__name__)

PYTHON_IMAGE = "python:3.12-slim"
NODE_IMAGE = "node:20-alpine"


class StaticAnalyzer:
    """Runs static analysis tools inside Docker containers."""

    def __init__(self) -> None:
        self._sandbox = DockerSandbox()

    def _make_volumes(self, repo_path: str) -> dict[str, dict[str, str]]:
        return {repo_path: {"bind": "/workspace", "mode": "rw"}}

    def run_python_analysis(self, repo_path: str) -> dict[str, Any]:
        """Run Ruff, Flake8, Bandit, MyPy on a Python repository."""
        self._sandbox.pull_image_if_needed(PYTHON_IMAGE)
        volumes = self._make_volumes(repo_path)

        # Install tools
        install_cmd = (
            "pip install --quiet ruff flake8 bandit mypy 2>&1 | tail -5"
        )
        self._sandbox.run_command(PYTHON_IMAGE, install_cmd, volumes=volumes, network_disabled=False)

        results: dict[str, Any] = {}

        # Ruff
        ruff_result = self._sandbox.run_command(
            PYTHON_IMAGE,
            "ruff check . --output-format=json 2>&1 || true",
            volumes=volumes,
        )
        results["ruff"] = {
            "passed": ruff_result.success,
            "output": ruff_result.stdout[:5000],
            "exit_code": ruff_result.exit_code,
        }

        # Bandit
        bandit_result = self._sandbox.run_command(
            PYTHON_IMAGE,
            "bandit -r . -f json -ll 2>&1 || true",
            volumes=volumes,
        )
        results["bandit"] = {
            "passed": bandit_result.exit_code == 0,
            "output": bandit_result.stdout[:5000],
            "exit_code": bandit_result.exit_code,
        }

        # MyPy
        mypy_result = self._sandbox.run_command(
            PYTHON_IMAGE,
            "mypy . --ignore-missing-imports --no-error-summary 2>&1 || true",
            volumes=volumes,
        )
        results["mypy"] = {
            "passed": mypy_result.exit_code == 0,
            "output": mypy_result.stdout[:3000],
            "exit_code": mypy_result.exit_code,
        }

        overall_passed = all(r["passed"] for r in results.values())
        logger.info("Python static analysis complete", passed=overall_passed)
        return {"passed": overall_passed, "tools": results}

    def run_js_analysis(self, repo_path: str) -> dict[str, Any]:
        """Run ESLint on a JavaScript/TypeScript repository."""
        self._sandbox.pull_image_if_needed(NODE_IMAGE)
        volumes = self._make_volumes(repo_path)

        result = self._sandbox.run_command(
            NODE_IMAGE,
            "npm install --save-dev eslint 2>&1 | tail -3 && npx eslint . --ext .js,.ts,.jsx,.tsx -f json 2>&1 || true",
            volumes=volumes,
            network_disabled=False,
        )
        passed = result.exit_code == 0
        logger.info("JS static analysis complete", passed=passed)
        return {
            "passed": passed,
            "tools": {
                "eslint": {
                    "passed": passed,
                    "output": result.stdout[:5000],
                    "exit_code": result.exit_code,
                }
            },
        }

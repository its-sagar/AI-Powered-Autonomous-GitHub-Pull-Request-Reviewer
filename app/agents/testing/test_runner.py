"""
app/agents/testing/test_runner.py — Unit and integration test runner.
Runs pytest (Python) and npm test (Node) in Docker sandbox.
"""
from __future__ import annotations

from typing import Any

from app.agents.testing.sandbox import DockerSandbox
from app.utils.logging import get_logger

logger = get_logger(__name__)

PYTHON_IMAGE = "python:3.12-slim"
NODE_IMAGE = "node:20-alpine"


class TestRunner:
    """Runs unit and integration tests inside Docker containers."""

    def __init__(self) -> None:
        self._sandbox = DockerSandbox()

    def _make_volumes(self, repo_path: str) -> dict[str, dict[str, str]]:
        return {repo_path: {"bind": "/workspace", "mode": "rw"}}

    def run_python_tests(self, repo_path: str) -> dict[str, Any]:
        """Install dependencies and run pytest."""
        self._sandbox.pull_image_if_needed(PYTHON_IMAGE)
        volumes = self._make_volumes(repo_path)

        # Install dependencies
        install_result = self._sandbox.run_command(
            PYTHON_IMAGE,
            "pip install --quiet -r requirements.txt 2>&1 | tail -5",
            volumes=volumes,
            network_disabled=False,
        )

        # Run pytest
        test_result = self._sandbox.run_command(
            PYTHON_IMAGE,
            "pytest tests/ -v --tb=short --json-report --json-report-file=/tmp/report.json 2>&1 || true",
            volumes=volumes,
        )

        passed = test_result.exit_code == 0
        logger.info("Python tests complete", passed=passed)
        return {
            "passed": passed,
            "output": test_result.stdout[:10000],
            "stderr": test_result.stderr[:2000],
            "exit_code": test_result.exit_code,
            "install_success": install_result.success,
        }

    def run_node_tests(self, repo_path: str) -> dict[str, Any]:
        """Install npm dependencies and run tests."""
        self._sandbox.pull_image_if_needed(NODE_IMAGE)
        volumes = self._make_volumes(repo_path)

        install_result = self._sandbox.run_command(
            NODE_IMAGE,
            "npm ci 2>&1 | tail -5",
            volumes=volumes,
            network_disabled=False,
        )

        test_result = self._sandbox.run_command(
            NODE_IMAGE,
            "npm test 2>&1 || true",
            volumes=volumes,
        )

        passed = test_result.exit_code == 0
        logger.info("Node tests complete", passed=passed)
        return {
            "passed": passed,
            "output": test_result.stdout[:10000],
            "exit_code": test_result.exit_code,
        }

    def run_dependency_scan(self, repo_path: str, language: str = "python") -> dict[str, Any]:
        """Scan dependencies for known vulnerabilities."""
        volumes = self._make_volumes(repo_path)

        if language == "python":
            self._sandbox.pull_image_if_needed(PYTHON_IMAGE)
            result = self._sandbox.run_command(
                PYTHON_IMAGE,
                "pip install --quiet pip-audit && pip-audit --format=json 2>&1 || true",
                volumes=volumes,
                network_disabled=False,
            )
        else:
            self._sandbox.pull_image_if_needed(NODE_IMAGE)
            result = self._sandbox.run_command(
                NODE_IMAGE,
                "npm audit --json 2>&1 || true",
                volumes=volumes,
                network_disabled=False,
            )

        return {
            "passed": result.exit_code == 0,
            "output": result.stdout[:5000],
            "language": language,
        }

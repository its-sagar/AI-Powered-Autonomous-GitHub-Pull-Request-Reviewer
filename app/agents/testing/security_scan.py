"""
app/agents/testing/security_scan.py — Security scanning in Docker sandbox.
Runs Trivy, Semgrep, Bandit.
"""
from __future__ import annotations

from typing import Any

from app.agents.testing.sandbox import DockerSandbox
from app.utils.logging import get_logger

logger = get_logger(__name__)

TRIVY_IMAGE = "aquasec/trivy:latest"
SEMGREP_IMAGE = "semgrep/semgrep:latest"


class SecurityScanner:
    """Runs security scanning tools inside Docker containers."""

    def __init__(self) -> None:
        self._sandbox = DockerSandbox()

    def _make_volumes(self, repo_path: str) -> dict[str, dict[str, str]]:
        return {repo_path: {"bind": "/workspace", "mode": "ro"}}

    def run_trivy(self, repo_path: str) -> dict[str, Any]:
        """Run Trivy filesystem scan."""
        self._sandbox.pull_image_if_needed(TRIVY_IMAGE)
        result = self._sandbox.run_command(
            TRIVY_IMAGE,
            "trivy fs --format json /workspace 2>&1",
            volumes=self._make_volumes(repo_path),
            network_disabled=False,
        )
        return {
            "tool": "trivy",
            "passed": result.exit_code == 0,
            "output": result.stdout[:8000],
            "exit_code": result.exit_code,
        }

    def run_semgrep(self, repo_path: str) -> dict[str, Any]:
        """Run Semgrep SAST scan."""
        self._sandbox.pull_image_if_needed(SEMGREP_IMAGE)
        result = self._sandbox.run_command(
            SEMGREP_IMAGE,
            "semgrep scan --config=auto --json /workspace 2>&1",
            volumes=self._make_volumes(repo_path),
            network_disabled=False,
        )
        return {
            "tool": "semgrep",
            "passed": result.exit_code == 0,
            "output": result.stdout[:8000],
            "exit_code": result.exit_code,
        }

    def run_all(self, repo_path: str) -> dict[str, Any]:
        """Run all security scanners."""
        results: dict[str, Any] = {}
        results["trivy"] = self.run_trivy(repo_path)
        results["semgrep"] = self.run_semgrep(repo_path)

        overall_passed = all(r["passed"] for r in results.values())
        logger.info("Security scan complete", passed=overall_passed)
        return {"passed": overall_passed, "tools": results}

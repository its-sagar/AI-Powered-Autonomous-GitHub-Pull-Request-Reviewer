"""
app/agents/testing/sandbox.py — Docker sandbox for isolated test execution.

NEVER executes code on the host machine.
Creates isolated containers, runs tests, destroys them.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import docker
from docker.errors import ContainerError, DockerException, ImageNotFound

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class SandboxResult:
    """Result from a sandbox execution."""
    success: bool
    stdout: str
    stderr: str
    exit_code: int
    duration_seconds: float
    command: str
    metadata: dict[str, Any] = field(default_factory=dict)


class DockerSandbox:
    """
    Manages isolated Docker containers for testing generated fixes.

    Security principles:
    - Each test run gets a fresh container.
    - Network is disabled by default for static analysis.
    - Memory and CPU limits are enforced.
    - Container is always destroyed after use.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        try:
            self._client = docker.from_env()
        except DockerException as exc:
            logger.error("Docker not available", error=str(exc))
            raise

    def run_command(
        self,
        image: str,
        command: str,
        working_dir: str = "/workspace",
        volumes: dict[str, dict[str, str]] | None = None,
        environment: dict[str, str] | None = None,
        network_disabled: bool = True,
        timeout: int | None = None,
    ) -> SandboxResult:
        """
        Run a command in an isolated Docker container.

        Args:
            image: Docker image to use.
            command: Shell command to run.
            working_dir: Working directory inside the container.
            volumes: Volume mounts {host_path: {"bind": container_path, "mode": "rw"}}.
            environment: Environment variables.
            network_disabled: Disable network access for security.
            timeout: Override default timeout in seconds.

        Returns:
            SandboxResult with output and exit code.
        """
        resolved_timeout = timeout or self._settings.sandbox_timeout_seconds
        start_time = time.time()
        container = None

        try:
            logger.info("Starting sandbox container", image=image, command=command[:100])

            container = self._client.containers.run(
                image=image,
                command=["sh", "-c", command],
                working_dir=working_dir,
                volumes=volumes or {},
                environment=environment or {},
                mem_limit=self._settings.sandbox_memory_limit,
                nano_cpus=int(self._settings.sandbox_cpu_limit * 1e9),
                network_disabled=network_disabled,
                detach=True,
                remove=False,
                stdout=True,
                stderr=True,
            )

            # Wait for container to finish
            result = container.wait(timeout=resolved_timeout)
            exit_code = result.get("StatusCode", -1)

            stdout = container.logs(stdout=True, stderr=False).decode("utf-8", errors="replace")
            stderr = container.logs(stdout=False, stderr=True).decode("utf-8", errors="replace")

            duration = time.time() - start_time
            logger.info(
                "Sandbox execution complete",
                exit_code=exit_code,
                duration=duration,
            )

            return SandboxResult(
                success=exit_code == 0,
                stdout=stdout,
                stderr=stderr,
                exit_code=exit_code,
                duration_seconds=duration,
                command=command,
            )

        except ContainerError as exc:
            duration = time.time() - start_time
            logger.error("Container error", error=str(exc))
            return SandboxResult(
                success=False,
                stdout="",
                stderr=str(exc),
                exit_code=1,
                duration_seconds=duration,
                command=command,
            )
        except Exception as exc:
            duration = time.time() - start_time
            logger.error("Sandbox execution failed", error=str(exc))
            return SandboxResult(
                success=False,
                stdout="",
                stderr=str(exc),
                exit_code=-1,
                duration_seconds=duration,
                command=command,
            )
        finally:
            # Always destroy the container
            if container:
                try:
                    container.remove(force=True)
                    logger.info("Container destroyed", container_id=container.id[:12])
                except Exception as exc:
                    logger.warning("Failed to remove container", error=str(exc))

    def pull_image_if_needed(self, image: str) -> bool:
        """Pull a Docker image if it's not already cached locally."""
        try:
            self._client.images.get(image)
            return True
        except ImageNotFound:
            logger.info("Pulling Docker image", image=image)
            try:
                self._client.images.pull(image)
                return True
            except Exception as exc:
                logger.error("Failed to pull image", image=image, error=str(exc))
                return False

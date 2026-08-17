"""
app/agents/architecture/agent.py — Architecture and design quality agent.
"""
from __future__ import annotations

from typing import Any

from app.agents.base import AgentFinding, BaseAgent
from app.prompts.system_prompts import ARCHITECTURE_SYSTEM
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ArchitectureAgent(BaseAgent):
    """Detects architectural issues: coupling, layer violations, circular deps."""

    @property
    def agent_type(self) -> str:
        return "architecture"

    @property
    def system_prompt(self) -> str:
        return ARCHITECTURE_SYSTEM

    async def analyze(
        self,
        diff: str,
        changed_files: list[dict[str, Any]],
        repo_full_name: str,
        focus_areas: list[str] | None = None,
    ) -> list[AgentFinding]:
        context = await self._get_context(
            repo_full_name,
            f"module dependency import architecture layer {diff[:300]}",
        )

        prompt = f"""Analyze this PR for architectural issues.

## Changed Files
{chr(10).join(f"- {f['filename']}" for f in changed_files)}

## Code Diff
```diff
{diff[:4000]}
```

## Codebase Context
{context}

Identify circular dependencies, tight coupling, layer violations. Return JSON findings."""

        raw = await self._llm.complete_json(prompt, self.system_prompt)
        findings = self._parse_findings(raw)
        logger.info("Architecture analysis complete", findings=len(findings))
        return findings

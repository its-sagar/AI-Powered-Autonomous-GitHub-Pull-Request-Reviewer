"""
app/agents/performance/agent.py — Performance analysis agent.
"""
from __future__ import annotations

from typing import Any

from app.agents.base import AgentFinding, BaseAgent
from app.prompts.system_prompts import PERFORMANCE_SYSTEM
from app.utils.logging import get_logger

logger = get_logger(__name__)


class PerformanceAgent(BaseAgent):
    """Detects performance issues (N+1, complexity, memory, etc.)."""

    @property
    def agent_type(self) -> str:
        return "performance"

    @property
    def system_prompt(self) -> str:
        return PERFORMANCE_SYSTEM

    async def analyze(
        self,
        diff: str,
        changed_files: list[dict[str, Any]],
        repo_full_name: str,
        focus_areas: list[str] | None = None,
    ) -> list[AgentFinding]:
        file_paths = [f["filename"] for f in changed_files]
        context = await self._get_context(
            repo_full_name,
            f"database query ORM performance loop {diff[:300]}",
            file_paths[:10],
        )

        focus_text = f"\n\nFocus on: {', '.join(focus_areas)}" if focus_areas else ""

        prompt = f"""Analyze this PR for performance issues.{focus_text}

## Changed Files
{chr(10).join(f"- {f['filename']}" for f in changed_files)}

## Code Diff
```diff
{diff[:4000]}
```

## Context
{context}

Find N+1 queries, expensive loops, algorithm complexity issues. Return JSON findings."""

        raw = await self._llm.complete_json(prompt, self.system_prompt)
        findings = self._parse_findings(raw)
        logger.info("Performance analysis complete", findings=len(findings))
        return findings

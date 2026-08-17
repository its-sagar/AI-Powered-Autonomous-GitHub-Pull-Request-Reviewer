"""
app/agents/style/agent.py — Code style and quality agent.
"""
from __future__ import annotations

from typing import Any

from app.agents.base import AgentFinding, BaseAgent
from app.prompts.system_prompts import STYLE_SYSTEM
from app.utils.logging import get_logger

logger = get_logger(__name__)


class StyleAgent(BaseAgent):
    """Analyzes code style, naming, documentation, and SOLID principles."""

    @property
    def agent_type(self) -> str:
        return "style"

    @property
    def system_prompt(self) -> str:
        return STYLE_SYSTEM

    async def analyze(
        self,
        diff: str,
        changed_files: list[dict[str, Any]],
        repo_full_name: str,
        focus_areas: list[str] | None = None,
    ) -> list[AgentFinding]:
        context = await self._get_context(
            repo_full_name,
            f"type hints docstring naming convention {diff[:300]}",
        )

        prompt = f"""Review this PR for code style and quality.

## Changed Files
{chr(10).join(f"- {f['filename']}" for f in changed_files)}

## Code Diff
```diff
{diff[:4000]}
```

## Context
{context}

Check SOLID principles, naming, type hints, documentation. Return JSON findings."""

        raw = await self._llm.complete_json(prompt, self.system_prompt)
        findings = self._parse_findings(raw)
        logger.info("Style analysis complete", findings=len(findings))
        return findings

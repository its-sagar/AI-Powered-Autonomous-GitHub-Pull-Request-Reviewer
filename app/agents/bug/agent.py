"""
app/agents/bug/agent.py — Bug detection agent.
"""
from __future__ import annotations

from typing import Any

from app.agents.base import AgentFinding, BaseAgent
from app.prompts.system_prompts import BUG_SYSTEM
from app.utils.logging import get_logger

logger = get_logger(__name__)


class BugAgent(BaseAgent):
    """Detects software bugs in Pull Request diffs."""

    @property
    def agent_type(self) -> str:
        return "bug"

    @property
    def system_prompt(self) -> str:
        return BUG_SYSTEM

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
            f"bug detection null pointer exception handling {diff[:300]}",
            file_paths[:10],
        )

        focus_text = ""
        if focus_areas:
            focus_text = f"\n\nFocus specifically on: {', '.join(focus_areas)}"

        prompt = f"""Analyze this Pull Request diff for bugs.
{focus_text}

## Changed Files
{chr(10).join(f"- {f['filename']}" for f in changed_files)}

## Code Diff
```diff
{diff[:4000]}
```

## Codebase Context
{context}

Find all bugs. Return JSON with findings array."""

        raw = await self._llm.complete_json(prompt, self.system_prompt)
        findings = self._parse_findings(raw)
        logger.info("Bug analysis complete", findings=len(findings), repo=repo_full_name)
        return findings

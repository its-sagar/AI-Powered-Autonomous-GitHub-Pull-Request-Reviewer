"""
app/agents/planner/agent.py — Planner agent.
Decides which specialized agents to run and in what order.
"""
from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent, AgentFinding
from app.prompts.system_prompts import PLANNER_SYSTEM
from app.utils.logging import get_logger

logger = get_logger(__name__)


class PlannerAgent(BaseAgent):
    """
    Orchestrates the multi-agent review pipeline.
    Analyzes the PR diff and produces a review plan.
    """

    @property
    def agent_type(self) -> str:
        return "planner"

    @property
    def system_prompt(self) -> str:
        return PLANNER_SYSTEM

    async def create_plan(
        self,
        diff: str,
        changed_files: list[dict[str, Any]],
        repo_full_name: str,
    ) -> dict[str, Any]:
        """
        Analyze a PR and return a review plan.

        Returns:
            Plan dict with 'agents' list and 'focus_areas' per agent.
        """
        file_list = "\n".join(
            f"- {f['filename']} ({f['status']})" for f in changed_files[:30]
        )
        prompt = f"""Analyze this Pull Request and create a review plan.

## Changed Files
{file_list}

## Diff (first 3000 chars)
```diff
{diff[:3000]}
```

Decide which agents to run and what to focus on."""

        context = await self._get_context(repo_full_name, diff[:500])
        if context:
            prompt += f"\n\n## Related Codebase Context\n{context}"

        plan = await self._llm.complete_json(prompt, self.system_prompt)

        logger.info(
            "Review plan created",
            agents=plan.get("agents", []),
            repo=repo_full_name,
        )
        return plan

    async def analyze(
        self,
        diff: str,
        changed_files: list[dict[str, Any]],
        repo_full_name: str,
        focus_areas: list[str] | None = None,
    ) -> list[AgentFinding]:
        """Planner does not produce findings directly."""
        return []

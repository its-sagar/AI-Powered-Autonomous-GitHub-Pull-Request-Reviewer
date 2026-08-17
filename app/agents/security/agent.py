"""
app/agents/security/agent.py — Security vulnerability detection agent.
"""
from __future__ import annotations

from typing import Any

from app.agents.base import AgentFinding, BaseAgent
from app.prompts.system_prompts import SECURITY_SYSTEM
from app.utils.logging import get_logger

logger = get_logger(__name__)


class SecurityAgent(BaseAgent):
    """Detects security vulnerabilities (OWASP Top 10 and beyond)."""

    @property
    def agent_type(self) -> str:
        return "security"

    @property
    def system_prompt(self) -> str:
        return SECURITY_SYSTEM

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
            f"authentication authorization security SQL injection {diff[:300]}",
            file_paths[:10],
        )

        focus_text = ""
        if focus_areas:
            focus_text = f"\n\nPay special attention to: {', '.join(focus_areas)}"

        prompt = f"""Perform a thorough security review of this Pull Request.
{focus_text}

## Changed Files
{chr(10).join(f"- {f['filename']} ({f['status']})" for f in changed_files)}

## Code Diff
```diff
{diff[:4000]}
```

## Codebase Context (authentication, DB, config)
{context}

Check for OWASP Top 10, hardcoded secrets, injection vulnerabilities, auth issues.
Return JSON with findings array."""

        raw = await self._llm.complete_json(prompt, self.system_prompt)
        findings = self._parse_findings(raw)
        logger.info("Security analysis complete", findings=len(findings), repo=repo_full_name)
        return findings

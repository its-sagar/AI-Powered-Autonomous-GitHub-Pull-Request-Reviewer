"""
app/agents/fix/agent.py — Fix generation agent.
Generates minimal unified diff patches for review findings.
"""
from __future__ import annotations

from typing import Any

from app.llm.factory import get_llm_client
from app.prompts.system_prompts import FIX_SYSTEM
from app.rag.retriever import CodeRetriever
from app.utils.logging import get_logger

logger = get_logger(__name__)


class FixGenerationAgent:
    """
    Generates minimal code fix patches.

    Rules:
    - Always generates unified diffs, never full file rewrites.
    - One patch per finding.
    - Never pushes or applies fixes — returns diff only.
    """

    def __init__(self) -> None:
        self._llm = get_llm_client()
        self._retriever = CodeRetriever()

    async def generate_fixes(
        self,
        findings: list[dict[str, Any]],
        diff: str,
        repo_full_name: str,
        repo_local_path: str,
    ) -> dict[str, Any]:
        """
        Generate fix patches for a list of findings.

        Args:
            findings: List of review finding dicts.
            diff: Original PR diff for context.
            repo_full_name: Repository full name.
            repo_local_path: Local path to cloned repository.

        Returns:
            Dict with patches list and explanation.
        """
        # Only fix critical and high severity findings
        actionable = [
            f for f in findings
            if f.get("severity") in ("critical", "high", "medium")
        ]

        if not actionable:
            return {"patches": [], "explanation": "No critical/high/medium findings to fix."}

        # Gather context for each finding
        context_parts = []
        for finding in actionable[:5]:  # limit to top 5 for token budget
            file_path = finding.get("file_path", "")
            if file_path:
                ctx = await self._retriever.retrieve(
                    repo_full_name=repo_full_name,
                    query=finding.get("description", ""),
                    top_k=3,
                    file_filter=[file_path],
                )
                if ctx:
                    context_parts.append(ctx)

        context = "\n\n".join(context_parts)

        findings_text = "\n".join([
            f"- [{f['severity'].upper()}] {f['title']}: {f['description'][:200]}"
            f" (file: {f.get('file_path', 'N/A')}, line: {f.get('line_start', 'N/A')})"
            for f in actionable
        ])

        prompt = f"""Generate minimal code fixes for these findings.

## Findings to Fix
{findings_text}

## Original PR Diff (context)
```diff
{diff[:2000]}
```

## Relevant Codebase Context
{context[:2000]}

Generate the minimal patches needed. Use unified diff format.
Do NOT rewrite entire files. Fix only the specific issues."""

        result = await self._llm.complete_json(prompt, FIX_SYSTEM)
        logger.info(
            "Fix generation complete",
            patches=len(result.get("patches", [])),
            repo=repo_full_name,
        )
        return result

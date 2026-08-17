"""
app/agents/base.py — Abstract base agent with LangGraph integration.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.llm.base import BaseLLMClient
from app.llm.factory import get_llm_client
from app.rag.retriever import CodeRetriever
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AgentFinding:
    """Structured finding from an agent."""

    def __init__(
        self,
        title: str,
        description: str,
        severity: str,
        agent_type: str,
        file_path: str | None = None,
        line_start: int | None = None,
        line_end: int | None = None,
        code_snippet: str | None = None,
        suggestion: str | None = None,
        confidence: float = 1.0,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.title = title
        self.description = description
        self.severity = severity
        self.agent_type = agent_type
        self.file_path = file_path
        self.line_start = line_start
        self.line_end = line_end
        self.code_snippet = code_snippet
        self.suggestion = suggestion
        self.confidence = confidence
        self.metadata = metadata or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "agent_type": self.agent_type,
            "file_path": self.file_path,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "code_snippet": self.code_snippet,
            "suggestion": self.suggestion,
            "confidence": self.confidence,
            "metadata": self.metadata,
        }


class BaseAgent(ABC):
    """Abstract base class for all review agents."""

    def __init__(self, llm_client: BaseLLMClient | None = None) -> None:
        self._llm = llm_client or get_llm_client()
        self._retriever = CodeRetriever()
        self._logger = get_logger(f"agent.{self.agent_type}")

    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Return the agent type identifier."""
        ...

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        ...

    @abstractmethod
    async def analyze(
        self,
        diff: str,
        changed_files: list[dict[str, Any]],
        repo_full_name: str,
        focus_areas: list[str] | None = None,
    ) -> list[AgentFinding]:
        """
        Analyze a PR diff and return findings.

        Args:
            diff: Unified diff of the PR.
            changed_files: List of changed file metadata.
            repo_full_name: GitHub repository full name.
            focus_areas: Specific areas to focus on from the planner.
        """
        ...

    async def _get_context(
        self,
        repo_full_name: str,
        query: str,
        file_paths: list[str] | None = None,
    ) -> str:
        """Retrieve relevant context from the vector database."""
        return await self._retriever.retrieve(
            repo_full_name=repo_full_name,
            query=query,
            top_k=8,
            file_filter=file_paths,
        )

    def _parse_findings(
        self,
        raw: dict[str, Any],
    ) -> list[AgentFinding]:
        """Parse raw LLM JSON response into AgentFinding objects."""
        findings = []
        for item in raw.get("findings", []):
            try:
                finding = AgentFinding(
                    title=item.get("title", "Untitled Finding"),
                    description=item.get("description", ""),
                    severity=item.get("severity", "info"),
                    agent_type=self.agent_type,
                    file_path=item.get("file_path"),
                    line_start=item.get("line_start"),
                    line_end=item.get("line_end"),
                    code_snippet=item.get("code_snippet"),
                    suggestion=item.get("suggestion"),
                    confidence=float(item.get("confidence", 1.0)),
                    metadata={k: v for k, v in item.items() if k not in {
                        "title", "description", "severity", "file_path",
                        "line_start", "line_end", "code_snippet", "suggestion", "confidence"
                    }},
                )
                findings.append(finding)
            except Exception as exc:
                self._logger.warning("Failed to parse finding", error=str(exc), item=item)
        return findings

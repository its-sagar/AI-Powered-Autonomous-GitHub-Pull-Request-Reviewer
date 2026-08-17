"""
app/llm/base.py — Abstract LLM client interface.
All LLM providers must implement this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseLLMClient(ABC):
    """Abstract base class for LLM provider clients."""

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
        max_tokens: int = 8192,
    ) -> str:
        """Generate a text completion."""
        ...

    @abstractmethod
    async def complete_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        """Generate a JSON-structured completion."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name string."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model name string."""
        ...

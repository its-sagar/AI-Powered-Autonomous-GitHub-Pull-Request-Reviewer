"""
app/llm/anthropic_client.py — Anthropic Claude LLM provider.
"""
from __future__ import annotations

import json
from typing import Any

import anthropic

from app.config import get_settings
from app.llm.base import BaseLLMClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude LLM provider."""

    def __init__(self, model: str | None = None) -> None:
        settings = get_settings()
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model_name = model or settings.anthropic_model

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model_name

    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
        max_tokens: int = 8192,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": self._model_name,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt

        response = await self._client.messages.create(**kwargs)
        block = response.content[0]
        return block.text if hasattr(block, "text") else ""

    async def complete_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON. No markdown, no explanation."
        text = await self.complete(json_prompt, system_prompt, temperature)
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        try:
            return json.loads(text)  # type: ignore[return-value]
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON from Anthropic", raw=text[:200])
            return {}

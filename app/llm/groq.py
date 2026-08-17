"""
app/llm/groq.py — Groq LLM provider using the Groq Python SDK.
"""
from __future__ import annotations

import json
from typing import Any

from groq import AsyncGroq

from app.config import get_settings
from app.llm.base import BaseLLMClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


class GroqClient(BaseLLMClient):
    """Groq LLM provider."""

    def __init__(self, model: str | None = None) -> None:
        settings = get_settings()

        self._client = AsyncGroq(
            api_key=settings.groq_api_key,
        )

        self._model_name = model or settings.llm_model

    @property
    def provider_name(self) -> str:
        return "groq"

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

        messages: list[dict[str, str]] = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        response = await self._client.chat.completions.create(
            model=self._model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return response.choices[0].message.content or ""

    async def complete_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:

        json_prompt = (
            f"{prompt}\n\n"
            "Respond ONLY with valid JSON. "
            "No markdown, no explanation."
        )

        messages: list[dict[str, str]] = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": json_prompt,
            }
        )

        response = await self._client.chat.completions.create(
            model=self._model_name,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )

        text = response.choices[0].message.content or "{}"

        try:
            return json.loads(text)  # type: ignore[return-value]

        except json.JSONDecodeError:
            logger.error(
                "Failed to parse JSON response",
                raw=text[:200],
            )
            return {}
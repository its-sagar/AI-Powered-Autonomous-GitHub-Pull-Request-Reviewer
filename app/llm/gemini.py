"""
app/llm/gemini.py — Gemini LLM provider using google-generativeai.
"""
from __future__ import annotations

import json
from typing import Any

import google.generativeai as genai

from app.config import get_settings
from app.llm.base import BaseLLMClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


class GeminiClient(BaseLLMClient):
    """Gemini LLM provider."""

    def __init__(self, model: str | None = None) -> None:
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        self._model_name = model or settings.llm_model
        self._model = genai.GenerativeModel(self._model_name)

    @property
    def provider_name(self) -> str:
        return "gemini"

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
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        config = genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        response = self._model.generate_content(full_prompt, generation_config=config)
        return response.text or ""

    async def complete_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON. No markdown, no explanation."
        text = await self.complete(json_prompt, system_prompt, temperature)
        # Strip markdown code fences if present
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        try:
            return json.loads(text)  # type: ignore[return-value]
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON response", raw=text[:200])
            return {}

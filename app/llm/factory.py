"""
app/llm/factory.py — LLM client factory.
Returns the correct provider based on configuration.
"""
from __future__ import annotations

from functools import lru_cache

from app.config import get_settings
from app.llm.base import BaseLLMClient


def get_llm_client(provider: str | None = None, model: str | None = None) -> BaseLLMClient:
    """
    Create and return an LLM client for the specified provider.

    Args:
        provider: Override the configured provider (gemini | openai | anthropic).
        model: Override the configured model name.

    Returns:
        A concrete BaseLLMClient implementation.
    """
    settings = get_settings()
    resolved_provider = provider or settings.llm_provider

    if resolved_provider == "gemini":
        from app.llm.groq import GroqClient
        return GroqClient(model=model)
    
    if resolved_provider == "gemini":
        from app.llm.gemini import GeminiClient
        return GeminiClient(model=model)

    if resolved_provider == "openai":
        from app.llm.openai_client import OpenAIClient
        return OpenAIClient(model=model)

    if resolved_provider == "anthropic":
        from app.llm.anthropic_client import AnthropicClient
        return AnthropicClient(model=model)

    raise ValueError(f"Unsupported LLM provider: {resolved_provider}")

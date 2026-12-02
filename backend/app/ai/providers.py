"""LLM provider abstraction supporting Gemini, OpenAI, Anthropic, Local Ollama, and Rule-Based fallback."""

from abc import ABC, abstractmethod
from typing import Optional

import httpx

from backend.app.core.config import get_settings


class LLMProvider(ABC):
    """Abstract interface for external or local LLM providers."""

    provider_name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required credentials/endpoint are configured."""

    @abstractmethod
    def generate_text(self, system_prompt: str, user_prompt: str, timeout: int = 20) -> str:
        """Send a prompt to the provider and return raw response text."""


class RuleBasedProvider(LLMProvider):
    """Offline deterministic marker provider (triggers rule-based planner without external API calls)."""

    provider_name = "rule_based"

    def is_configured(self) -> bool:
        return True

    def generate_text(self, system_prompt: str, user_prompt: str, timeout: int = 20) -> str:
        raise RuntimeError("RuleBasedProvider does not perform remote LLM generation.")


class OpenAICompatibleProvider(LLMProvider):
    """HTTP client for OpenAI, Gemini OpenAI-compat, and local Ollama/LM Studio endpoints."""

    def __init__(self, provider_name: str, base_url: str, api_key: str, model: str) -> None:
        self.provider_name = provider_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    def generate_text(self, system_prompt: str, user_prompt: str, timeout: int = 20) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return str(data["choices"][0]["message"]["content"])


class AnthropicProvider(LLMProvider):
    """HTTP client for Anthropic Messages API."""

    provider_name = "anthropic"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate_text(self, system_prompt: str, user_prompt: str, timeout: int = 20) -> str:
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 1024,
            "temperature": 0.1,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        blocks = data.get("content", [])
        return str(blocks[0].get("text", "")) if blocks else ""


def get_llm_provider(provider_override: Optional[str] = None) -> LLMProvider:
    """Resolve the configured LLMProvider from settings or explicit override."""
    settings = get_settings()
    choice = (provider_override or settings.LLM_PROVIDER or "rule_based").lower().strip()

    if choice == "gemini":
        return OpenAICompatibleProvider(
            provider_name="gemini",
            base_url=settings.GEMINI_BASE_URL,
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
        )
    if choice == "openai":
        return OpenAICompatibleProvider(
            provider_name="openai",
            base_url="https://api.openai.com/v1",
            api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
        )
    if choice == "anthropic":
        return AnthropicProvider(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.ANTHROPIC_MODEL,
        )
    if choice == "local":
        return OpenAICompatibleProvider(
            provider_name="local",
            base_url=settings.LOCAL_LLM_BASE_URL,
            api_key=settings.LOCAL_LLM_API_KEY or "ollama",
            model=settings.LOCAL_LLM_MODEL,
        )
    return RuleBasedProvider()
